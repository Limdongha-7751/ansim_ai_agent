"""Phase 3 읽기 전용 도구 규격. 현재 호출은 명시적으로 거부한다."""
def get_broadcast(query: str, user: dict) -> dict:
    """세션별 사용자 대상 방송 조회 도구 (미구현)."""
    raise NotImplementedError('Phase 3: 방송 조회 도구 연동 예정')

def search_guide(query: str) -> dict:
    """검증된 공식 안전자료 RAG 조회 (미구현)."""
    raise NotImplementedError('Phase 3: 안전자료 도구 연동 예정')

def calculate_time(start_time: str, end_time: str) -> dict:
    """시간대가 포함된 두 ISO8601 시각의 차이 도구 (미구현)."""
    raise NotImplementedError('Phase 3: 시간 계산 도구 연동 예정')
