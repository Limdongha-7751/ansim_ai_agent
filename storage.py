"""단일 프로세스 JSON 저장소: 읽기-수정-교체 전체를 공유 RLock으로 보호한다."""
import copy
import json
import os
import tempfile
from uuid import uuid4
from datetime import datetime
import config
import clock
from safety import TYPE_LEVEL, classify_level, finalize_level

LOCK = clock.LOCK


def _read() -> dict:
    if not config.DB_PATH.exists():
        return {'broadcasts': [], 'acks': [], 'alerts': []}
    with config.DB_PATH.open(encoding='utf-8') as f:
        data = json.load(f)  # 손상된 JSON은 오류를 드러내고 보존한다.
    if not isinstance(data, dict) or any(not isinstance(data.get(k), list) for k in ('broadcasts', 'acks', 'alerts')):
        raise ValueError('저장소 구조가 올바르지 않습니다.')
    return data


def _write(data: dict):
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=config.DB_PATH.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, config.DB_PATH)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def transaction(change):
    """콜백의 조건 검사와 변경을 함께 잠그고, 실패 시 파일을 변경하지 않는다."""
    with LOCK:
        data = _read()
        result = change(data)
        _write(data)
        return copy.deepcopy(result)


def snapshot() -> dict:
    with LOCK:
        return copy.deepcopy(_read())


def iso(value):
    if value is None:
        return None
    return clock.aware(datetime.fromisoformat(value) if isinstance(value, str) else value).isoformat()


def add_broadcast(fields: dict) -> dict:
    if fields.get('target_dong') not in ('101동', '102동', '전체'):
        raise ValueError('대상 동을 확인하세요.')
    if not isinstance(fields.get('raw_text'), str) or not fields['raw_text'].strip():
        raise ValueError('방송 원고를 입력하세요.')
    if not isinstance(fields.get('type'), str) or not fields['type'].strip():
        raise ValueError('방송 유형을 입력하세요.')
    start, recovery = iso(fields.get('start_time')), iso(fields.get('recovery_time'))
    if start is None:
        raise ValueError('시작 시각이 필요합니다.')
    if recovery and recovery < start:
        raise ValueError('복구 시각은 시작 시각 이후여야 합니다.')
    def create(data):
        now = clock.get_sim_time()
        b = {key: fields[key] for key in ('type', 'target_dong', 'raw_text')}
        b.update(id='B' + uuid4().hex, start_time=start, recovery_time=recovery,
                 created_at=now.isoformat(), needs_review=fields['type'] not in TYPE_LEVEL,
                 ai_status='not_implemented')
        b = finalize_level(b, classify_level(b['type'], b['raw_text']), now)
        data['broadcasts'].append(b)
        return b
    return transaction(create)


def list_broadcasts() -> list:
    return snapshot()['broadcasts']


def get_broadcast(broadcast_id: str) -> dict | None:
    return next((b for b in list_broadcasts() if b['id'] == broadcast_id), None)


def update_broadcast(broadcast: dict):
    """후속 AI는 위험도만 상향 가능. 기본 원고·식별자·기한은 덮어쓰지 않는다."""
    def update(data):
        for i, existing in enumerate(data['broadcasts']):
            if existing['id'] == broadcast['id']:
                data['broadcasts'][i] = finalize_level(existing, broadcast['final_level'], clock.get_sim_time())
                return data['broadcasts'][i]
        raise KeyError('삭제되었거나 없는 방송입니다.')
    return transaction(update)


def reset_all():
    with LOCK:
        _read()  # 손상된 파일을 초기화로 조용히 덮어쓰지 않는다.
        _write({'broadcasts': [], 'acks': [], 'alerts': []})
        clock.reset_clock()
