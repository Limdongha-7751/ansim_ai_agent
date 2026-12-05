"""읽기 전용 두 도구. 사용자 정보는 모델 인자가 아닌 ContextVar로 주입한다."""
from contextlib import contextmanager
from contextvars import ContextVar
import notification
import storage
import rag

_user = ContextVar('ansim_user', default=None)
BROADCAST_TOPICS = {
    'water': ('단수', '물', '수도'),
    'power': ('정전',),
    'elevator': ('엘리베이터', '승강기'),
    'inspection': ('점검',),
}
BROADCAST_WORDS = ('물', '수도', '단수', '정전', '점검', '복구', '방송', '우리 동', '엘리베이터', '승강기')
GUIDE_WORDS = ('폭염', '더위', '더운', '한파', '추위', '추울', '추운', '추운데', '화재', '불', '태풍')


@contextmanager
def user_context(user: dict):
    canonical = next((u for u in notification.USERS if u['user_id'] == user.get('user_id')), None)
    if canonical is None:
        raise ValueError('알 수 없는 가상 사용자입니다.')
    token = _user.set(dict(canonical))
    try:
        yield
    finally:
        _user.reset(token)


def validate_query(query: str):
    if not isinstance(query, str) or not query.strip() or len(query) > 4000:
        raise ValueError('질문은 1~4000자 문자열이어야 합니다.')


def expected_tool(query: str) -> str | None:
    # 안전 질문에 '불' 등 안전어가 있으면 관리 공지보다 안전 검색을 우선한다.
    if any(word in query for word in GUIDE_WORDS):
        return 'search_guide'
    if any(word in query for word in BROADCAST_WORDS):
        return 'get_broadcast'
    return None


def get_broadcast(query: str) -> dict:
    """아파트 관리사무소 방송을 조회한다. 물·단수·정전·점검·복구 시각·우리 동 해당 여부 질문에 사용한다."""
    validate_query(query)
    user = _user.get()
    if user is None:
        raise ValueError('사용자 컨텍스트가 필요합니다.')
    broadcasts = [b for b in reversed(storage.list_broadcasts()) if notification.target_matches(b, user)]
    # 구체 유형 질문에는 관련 공지가 없으면 false. 일반 질문에만 최신 방송을 사용한다.
    topics = [words for words in BROADCAST_TOPICS.values() if any(w in query for w in words)]
    if topics:
        broadcasts = [b for b in broadcasts if all(
            any(w in b['type'] + ' ' + b['raw_text'] for w in words) for words in topics)]
    if not broadcasts:
        return {'found': False}
    return {'found': True, 'broadcast': broadcasts[0]}


def search_guide(query: str) -> dict:
    """폭염, 한파, 화재 등 공식 재난안전 행동요령을 검색한다."""
    validate_query(query)
    results = rag.search(query)
    return {'found': True, 'guides': results} if results else {'found': False, 'status': rag.get_status()}


LLM_TOOLS = [get_broadcast, search_guide]
