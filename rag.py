"""검증된 문서만 문단별 임베딩. 키워드 대체 없이 실패/자료 부재를 명시한다."""
import hashlib
import logging
from threading import RLock
import numpy as np
import yaml
import config
import ai_runtime

logger = logging.getLogger(__name__)
_cache = {}
_lock = RLock()
_status = '검증된 공식 자료 없음'


def _set_status(value):
    global _status
    with _lock:
        _status = value


def get_status():
    with _lock:
        return _status


def _documents():
    docs = []
    for path in sorted(config.GUIDES_PATH.glob('*.md')):
        source = path.read_text(encoding='utf-8').replace('\r\n', '\n')
        if not source.startswith('---\n'):
            continue
        parts = source.split('---', 2)
        if len(parts) != 3:
            continue
        meta = yaml.safe_load(parts[1])
        if not isinstance(meta, dict) or meta.get('verified') is not True:
            continue
        if not all(isinstance(meta.get(k), str) and meta[k].strip() for k in ('title', 'publisher', 'source_url')):
            continue
        if not meta['source_url'].startswith(('https://', 'http://')):
            continue
        for paragraph in parts[2].strip().split('\n\n'):
            if paragraph.strip():
                docs.append({'text': paragraph.strip(), 'source_url': meta['source_url'],
                             'title': meta['title'], 'publisher': meta['publisher']})
    return docs


def _embed(texts):
    # Colab 실측: bge-m3에 21개 문단을 한 번에 보내면 26초(타임아웃 초과), 1개씩은 약 0.02초.
    # 따라서 문단을 1개씩 임베딩한다. 결과 형식(행렬)과 검증 로직은 동일하다.
    client = ai_runtime.client()
    rows = []
    for text in texts:
        response = client.embed(model=config.EMBEDDING_MODEL, input=[text],
            keep_alive=config.KEEP_ALIVE)
        rows.extend(response['embeddings'])
    vectors = np.asarray(rows, dtype=float)
    if vectors.ndim != 2 or len(vectors) != len(texts) or not np.isfinite(vectors).all():
        raise ValueError('임베딩 형식 오류')
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if (norms == 0).any():
        raise ValueError('0 벡터 임베딩')
    return vectors / norms


def build_index():
    try:
        docs = _documents()
        if not docs:
            _set_status('검증된 공식 자료 없음')
            return [], None
        digest = hashlib.sha256(repr((config.EMBEDDING_MODEL, config.OLLAMA_HOST, docs)).encode()).hexdigest()
        with _lock:
            vectors = _cache.get(digest)
        if vectors is None:
            vectors = _embed([d['text'] for d in docs])  # 계산 중 저장소/캐시 잠금을 잡지 않는다.
            with _lock:
                _cache.clear()
                _cache[digest] = vectors
        _set_status('검증된 공식 자료 색인 준비 완료')
        return docs, vectors
    except Exception as exc:
        logger.warning('RAG 색인 실패: %s', exc)
        _set_status(f'임베딩/자료 처리 사용 불가: {exc}')
        return [], None


def search(query: str, k: int = 3) -> list:
    if not isinstance(query, str) or not query.strip() or type(k) is not int or k < 1:
        return []
    docs, vectors = build_index()
    if not docs:
        return []
    try:
        q = _embed([query])[0]
        scores = vectors @ q
        indexes = np.argsort(-scores)[:k]
        results = [dict(docs[i], score=float(scores[i])) for i in indexes if scores[i] >= config.RAG_MIN_SCORE]
        _set_status('검색 완료' if results else '관련 공식 자료 없음 (유사도 기준 미달)')
        return results
    except Exception as exc:
        logger.warning('RAG 검색 실패: %s', exc)
        _set_status(f'임베딩 검색 사용 불가: {exc}')
        return []
