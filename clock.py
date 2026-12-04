"""실시간과 분리된 시연 시계. 저장소와 같은 잠금으로 초기화도 원자 처리한다."""
from datetime import datetime, timedelta
from threading import RLock
from config import KST

LOCK = RLock()
_time = datetime.now(KST).replace(hour=8, minute=0, second=0, microsecond=0)


def aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('시간대가 포함된 시각이 필요합니다.')
    return value.astimezone(KST)


def get_sim_time() -> datetime:
    with LOCK:
        return _time


def advance(minutes: int):
    global _time
    if type(minutes) is not int or minutes < 0:
        raise ValueError('0 이상의 정수 분을 입력하세요.')
    with LOCK:
        _time += timedelta(minutes=minutes)
        return _time


def reset_clock(start: datetime | None = None):
    global _time
    with LOCK:
        _time = aware(start) if start is not None else datetime.now(KST).replace(
            hour=8, minute=0, second=0, microsecond=0)
        return _time
