from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import pytest
import clock
import config
import notification as n
import safety
import storage as s

@pytest.mark.parametrize('kind,text,level', [
    ('실제 화재', '화재', 3), ('화재 대피 훈련', '오후 2시에 화재 대피 훈련을 합니다.', 0),
    ('생활 안내', '훈련이 아닙니다. 실제 화재입니다.', 3),
    ('생활 안내', '지금 101동에서 화재가 발생했습니다.', 3),
    ('생활 안내', '화재 발생 시 행동요령 교육', 0),
    ('시설 점검', '소방시설 정기점검', 0), ('한파 대비', '한파', 2),
    ('폭염 안내', '폭염', 1), ('미상', '안내', 1),
    ('화재 대피 훈련', '화재가 발생했습니다라는 가정으로 훈련합니다.', 0),
    ('생활 안내', '가스가 누출되고 있습니다.', 3)])
def test_classify(kind, text, level):
    assert safety.classify_level(kind, text) == level

@pytest.mark.parametrize('value', [-1, 4, True, '2', None, 1.5])
def test_invalid_level(value):
    with pytest.raises(ValueError):
        safety.finalize_level({}, value, clock.get_sim_time())

def test_upgrade_deadline(make):
    b = make('폭염 안내')
    b = s.update_broadcast(dict(b, final_level=2))
    assert b['ack_deadline'] == '2026-12-05T08:30:00+09:00'
    clock.advance(10)
    assert s.update_broadcast(dict(b, final_level=0))['ack_deadline'] == b['ack_deadline']
    b = s.update_broadcast(dict(b, final_level=3))
    assert b['ack_deadline'] is None
    assert s.update_broadcast(dict(b, final_level=2))['final_level'] == 3

def test_target_and_null(make):
    b = make('단수 안내')
    assert n.target_matches(b, n.USERS[0])
    assert not n.target_matches(b, n.USERS[1])
    assert s.get_broadcast(b['id'])['recovery_time'] is None
    b['raw_text'] = '외부 변경'
    assert s.get_broadcast(b['id'])['raw_text'] != '외부 변경'
    b = make(target='전체')
    assert all(n.target_matches(b, u) for u in n.USERS)

def test_unknown_review(make):
    assert make('알 수 없음')['needs_review'] is True

def test_ack_prevents_alert(make):
    b = make()
    n.ack(b['id'], 'U001')
    n.ack(b['id'], 'U001')
    clock.advance(30)
    n.check_all()
    assert n.list_alerts() == []
    assert len(s.snapshot()['acks']) == 1

def test_boundary_and_dedup(make):
    b = make()
    clock.advance(29)
    assert not n.check_and_create_alert(b['id'], 'U001')
    assert n.list_alerts() == []
    clock.advance(1)
    assert n.check_and_create_alert(b['id'], 'U001')
    assert n.list_alerts()[0]['message'] == '한파 안내 방송에 아직 확인 표시가 없습니다.'
    clock.advance(60)
    n.check_all()
    n.ack(b['id'], 'U001')
    n.check_all()
    assert len(n.list_alerts()) == 1

def test_non_target(make):
    b = make()
    with pytest.raises(ValueError):
        n.ack(b['id'], 'U002')
    clock.advance(30)
    assert not n.check_and_create_alert(b['id'], 'U002')
    assert not n.check_and_create_alert(b['id'], 'missing')

@pytest.mark.parametrize('kind', ['생활 안내', '폭염 안내', '실제 화재'])
def test_no_alert_other_levels(make, kind):
    b = make(kind)
    clock.advance(100)
    n.check_all()
    assert b['ack_deadline'] is None
    assert n.list_alerts() == []

def test_concurrent_broadcasts(make):
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: make(), range(100)))
    assert len({b['id'] for b in results}) == 100
    assert len(s.list_broadcasts()) == 100
    assert len(json.loads(config.DB_PATH.read_text())['broadcasts']) == 100

def test_concurrent_alerts(make):
    b = make()
    clock.advance(30)
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: n.check_and_create_alert(b['id'], 'U001'), range(100)))
    assert sum(results) == 1
    assert len(n.list_alerts()) == 1

def test_concurrent_acks(make):
    b = make()
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda _: n.ack(b['id'], 'U001'), range(100)))
    assert len(s.snapshot()['acks']) == 1

def test_reset(make):
    b = make()
    clock.advance(30)
    n.check_all()
    n.ack(b['id'], 'U001')
    s.reset_all()
    assert s.snapshot() == {'broadcasts': [], 'acks': [], 'alerts': []}
    assert clock.get_sim_time().hour == 8
    assert clock.get_sim_time().minute == 0
    with pytest.raises(KeyError):
        s.update_broadcast(b)

def test_corrupt_json():
    config.DB_PATH.write_text('{bad')
    with pytest.raises(json.JSONDecodeError):
        s.list_broadcasts()
    with pytest.raises(json.JSONDecodeError):
        s.reset_all()
    assert config.DB_PATH.read_text() == '{bad'

@pytest.mark.parametrize('minutes', [-1, 1.2, True, '1'])
def test_invalid_advance(minutes):
    with pytest.raises(ValueError):
        clock.advance(minutes)

def test_clock_concurrent():
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda _: clock.advance(1), range(60)))
    assert clock.get_sim_time().hour == 9
    with pytest.raises(ValueError):
        clock.reset_clock(datetime(2026, 1, 1))

@pytest.mark.parametrize('patch', [dict(target_dong='103동'), dict(raw_text=''),
    dict(start_time='2026-12-05T08:00:00'), dict(start_time=None),
    dict(recovery_time='2026-12-05T07:00:00+09:00')])
def test_invalid_broadcast(patch):
    fields = dict(type='단수 안내', target_dong='101동', raw_text='단수', start_time=clock.get_sim_time().isoformat())
    with pytest.raises(ValueError):
        s.add_broadcast(fields | patch)
    assert s.list_broadcasts() == []
