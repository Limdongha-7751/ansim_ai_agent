"""문서·임베딩은 모두 fixture/mock. 공식 자료를 확보했다고 주장하지 않는다."""
from types import SimpleNamespace
import numpy as np
import pytest
import config
import rag
import ai_runtime


@pytest.fixture
def documents(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'GUIDES_PATH', tmp_path)
    monkeypatch.setattr(rag, '_cache', {})
    def write(verified=True, text='테스트 첫 문단\n\n테스트 두 번째 문단'):
        (tmp_path / 'fixture.md').write_text(f'---\ntitle: fixture\npublisher: fixture\nsource_url: https://example.invalid/fixture\nverified: {str(verified).lower()}\n---\n{text}\n')
    return write


def test_unverified_never_embedded(documents, monkeypatch):
    documents(False)
    monkeypatch.setattr(ai_runtime, 'client', lambda: pytest.fail('미검증 문서 임베딩 금지'))
    assert rag.search('폭염') == []
    assert rag.get_status() == '검증된 공식 자료 없음'


def test_cosine_threshold_and_cache(documents, monkeypatch):
    documents()
    calls = []
    def embed(**kw):
        calls.append(kw)
        return {'embeddings': [[1., 0.], [0., 1.]] if len(kw['input']) == 2 else [[1., 0.]]}
    monkeypatch.setattr(ai_runtime, 'client', lambda: SimpleNamespace(embed=embed))
    results = rag.search('테스트')
    assert len(results) == 1
    assert results[0]['text'] == '테스트 첫 문단'
    assert results[0]['score'] == pytest.approx(1)
    rag.search('다른 질문')
    assert len(calls) == 3  # 문서 1회 + 쿼리 2회
    assert calls[0]['model'] == 'bge-m3'
    documents(text='바뀐 첫 문단\n\n둘째')
    rag.search('다른 질문')
    assert len(calls) == 5


def test_below_threshold(documents, monkeypatch):
    documents(text='fixture')
    vectors = iter([np.array([[1., 0.]]), np.array([[0., 1.]])])
    monkeypatch.setattr(rag, '_embed', lambda texts: next(vectors))
    assert rag.search('무관') == []
    assert '기준 미달' in rag.get_status()


@pytest.mark.parametrize('where', ['document', 'query'])
def test_embedding_errors(documents, monkeypatch, where):
    documents(text='fixture')
    count = 0
    def embed(texts):
        nonlocal count
        count += 1
        if where == 'document' or count == 2:
            raise ConnectionError('mock embed unavailable')
        return np.array([[1., 0.]])
    monkeypatch.setattr(rag, '_embed', embed)
    assert rag.search('질문') == []
    assert 'unavailable' in rag.get_status()
