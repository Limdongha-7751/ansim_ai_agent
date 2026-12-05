"""한 번의 비동기 예열과 Ollama 클라이언트 설정. 저장소 잠금과 독립적이다."""
from threading import Event, Lock, Thread
import logging
import ollama
import config

logger = logging.getLogger(__name__)
_lock = Lock()
_done = Event()
_state = 'not_started'
_error = None


def client(timeout=None):
    return ollama.Client(host=config.OLLAMA_HOST, timeout=timeout or config.LLM_TIMEOUT)


def chat(messages, **kwargs):
    return client().chat(model=config.LLM_MODEL, messages=messages,
        options=dict(config.LLM_OPTIONS), keep_alive=config.KEEP_ALIVE, **kwargs)


def status() -> str:
    if not config.AI_ENABLED:
        return 'AI 비활성화 — 방송 카드·긴급 안내·보호자 알림은 정상 작동'
    with _lock:
        state = _state
    if state == 'ready':
        return 'AI 준비 완료'
    if state == 'error':
        return 'AI 사용 불가 — 방송 카드·긴급 안내·보호자 알림은 정상 작동'
    return 'AI 준비 중(모델 로딩)'


def ready() -> bool:
    with _lock:
        return config.AI_ENABLED and _state == 'ready'


def _warmup():
    global _state, _error
    try:
        client(config.WARMUP_TIMEOUT).chat(model=config.LLM_MODEL,
            messages=[{'role': 'user', 'content': '준비'}],
            options=dict(config.LLM_OPTIONS), keep_alive=config.KEEP_ALIVE)
        # 임베딩 모델(bge-m3)도 미리 GPU에 올리고 공식 자료 색인을 만들어 둔다.
        # 실패해도 LLM 질의응답은 사용할 수 있으므로 경고만 남긴다(RAG는 '자료 없음'으로 안전 처리).
        try:
            client(config.WARMUP_TIMEOUT).embed(model=config.EMBEDDING_MODEL, input='준비',
                keep_alive=config.KEEP_ALIVE)
            import rag
            rag.build_index()
        except Exception as exc:
            logger.warning('임베딩 예열 실패: %s', exc)
        with _lock:
            _state = 'ready'
    except Exception as exc:
        logger.warning('Ollama 예열 실패: %s', exc)
        with _lock:
            _state, _error = 'error', str(exc)
    finally:
        _done.set()


def start_warmup():
    global _state
    if not config.AI_ENABLED:
        return
    with _lock:
        if _state != 'not_started':
            return
        _state = 'warming'
        Thread(target=_warmup, daemon=True, name='ansim-warmup').start()


def wait_ready() -> bool:
    start_warmup()
    if not config.AI_ENABLED:
        return False
    _done.wait(config.WARMUP_TIMEOUT + 1)
    return ready()
