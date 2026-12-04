"""확인 표시와 보호자 모의 알림. 외부 발송 기능은 없다."""
import json
from datetime import datetime
import config
import clock
import storage

USERS = json.loads((config.ROOT / 'data/users.json').read_text(encoding='utf-8'))


def target_matches(broadcast: dict, user: dict) -> bool:
    return broadcast['target_dong'] in ('전체', user['dong'])


def _pair(data, broadcast_id, user_id):
    b = next((b for b in data['broadcasts'] if b['id'] == broadcast_id), None)
    u = next((u for u in USERS if u['user_id'] == user_id), None)
    return b, u


def ack(broadcast_id: str, user_id: str):
    def record(data):
        b, u = _pair(data, broadcast_id, user_id)
        if not b or not u or not target_matches(b, u) or b['final_level'] == 3:
            raise ValueError('확인 대상 방송이 아닙니다.')
        existing = next((a for a in data['acks'] if a['broadcast_id'] == broadcast_id and a['user_id'] == user_id), None)
        if existing:
            return existing
        a = dict(broadcast_id=broadcast_id, user_id=user_id, acked_at=clock.get_sim_time().isoformat())
        data['acks'].append(a)
        return a
    return storage.transaction(record)


def _create(data, b, u):
    if not b or not u or not target_matches(b, u) or b['final_level'] != 2 or not b['ack_deadline']:
        return False
    pair = lambda row: row['broadcast_id'] == b['id'] and row['user_id'] == u['user_id']
    if any(pair(a) for a in data['acks']) or any(pair(a) for a in data['alerts']):
        return False
    if clock.get_sim_time() < datetime.fromisoformat(b['ack_deadline']):
        return False
    title = '한파 안내' if b['type'] == '한파 대비' else b['type']
    data['alerts'].append(dict(broadcast_id=b['id'], user_id=u['user_id'],
        created_at=clock.get_sim_time().isoformat(), message=f'{title} 방송에 아직 확인 표시가 없습니다.', simulated=True))
    return True


def check_and_create_alert(broadcast_id: str, user_id: str) -> bool:
    return storage.transaction(lambda data: _create(data, *_pair(data, broadcast_id, user_id)))


def check_all():
    def check(data):
        return sum(_create(data, b, u) for b in data['broadcasts'] for u in USERS)
    return storage.transaction(check)


def list_alerts() -> list:
    return storage.snapshot()['alerts']
