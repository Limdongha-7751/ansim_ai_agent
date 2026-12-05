import config
import pytest
import app
import storage
import notification
import clock
import agent
import rag
import graph
import tools


def test_card_and_target(make):
    b = make('단수 안내', text='<script>alert(1)</script>')
    home = app.refresh('U001', None)
    other = app.refresh('U002', None)
    assert '우리 집에 해당하는 방송입니다.' in home[1]
    assert '우리 집에는 해당 없음' in other[1]
    assert '복구 시각: 미정' in home[1]
    assert '<script>' not in home[1]
    assert home[2]['value'] == b['id']
    assert other[2]['value'] is None


def test_urgent_priority(make):
    emergency = make('실제 화재', text='실제 화재입니다.')
    make('한파 대비')
    home = app.refresh('U001', None)
    assert home[1].index('실제 화재') < home[1].index('한파 대비')
    assert home[3]['visible'] is True
    assert home[4]['visible'] is True
    assert not app.refresh('U002', None)[3]['visible']
    assert emergency['id'] not in [v for _, v in home[2]['choices']]


def test_gas_not_fire_panel(make):
    make('실제 가스 누출', text='가스가 누출되고 있습니다.')
    home = app.refresh('U001', None)
    assert home[3]['visible'] is True
    assert home[4]['visible'] is False


def test_timer_notification(make):
    make()
    app.move(29)
    assert app.refresh('U001', None)[5] == '모의 알림 0건'
    app.move(1)
    assert app.refresh('U001', None)[5] == '모의 알림 1건'
    app.move(30)
    assert app.refresh('U001', None)[5] == '모의 알림 1건'


def test_ack_ui(make):
    b = make()
    assert '저장' in app.acknowledge(b['id'], 'U001')
    app.move(30)
    assert app.refresh('U001', b['id'])[5] == '모의 알림 0건'
    assert '확인 완료' in app.refresh('U001', b['id'])[1]


def test_no_fake_ai(monkeypatch):
    # Phase 3 전환이 명시 허용된 테스트: 미구현 반환 대신 실제 도구 경로를 mock 검증.
    import ai_runtime
    monkeypatch.setattr(ai_runtime, 'ready', lambda: True)
    responses = iter([
        {'message': {'tool_calls': [{'function': {'name': 'get_broadcast', 'arguments': {'query': '물은 언제 나와요?'}}}]}},
        {'message': {'content': '임의 방송을 만들면 안 됩니다.'}},
    ])
    monkeypatch.setattr(ai_runtime, 'chat', lambda **kwargs: next(responses))
    result = agent.answer('물은 언제 나와요?', notification.USERS[0])
    assert result['status'] == 'unavailable'
    assert result['log'][0]['route'] == 'llm'
    assert result['log'][0]['result'] == {'found': False}
    assert not hasattr(tools, 'calculate_time')

def _unverified_copy(tmp_path):
    # 실제 공식 자료와 분리된 미검증 템플릿으로 '미검증 시 문구 미출력' 정책을 검증한다.
    import json
    data = json.loads(config.FIRE_GUIDE_PATH.read_text(encoding='utf-8'))
    for group in data.values():
        group['verified'] = False
        for option in group.get('escape_options', {}).values():
            option.update(text=None, source_url=None, verified=False)
    path = tmp_path / 'fire_guide_unverified.json'
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return path


@pytest.mark.parametrize('situation', list(app.FIRE_SITUATIONS))
def test_unverified_guides(situation, tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'FIRE_GUIDE_PATH', _unverified_copy(tmp_path))
    assert '미검증' in app.fire_guide(situation, '모름')


@pytest.mark.parametrize('situation', list(app.FIRE_SITUATIONS))
@pytest.mark.parametrize('escape_possible', ['가능', '불가능', '모름'])
def test_verified_official_guides(situation, escape_possible):
    # data/fire_guide.json의 공식 자료(아파트 입주자 화재 피난행동요령)가 모든 분기에 연결되는지 확인한다.
    out = app.fire_guide(situation, escape_possible)
    assert '미검증' not in out and '출처:' in out


def test_registration(make):
    assert '등록 완료' in app.register('단수 안내', '101동', clock.get_sim_time().isoformat(), '', '단수')
    assert storage.list_broadcasts()[0]['recovery_time'] is None


def test_newest_first_same_sim_time(make):
    make('단수 안내', text='첫 번째 원고')
    make('단수 안내', text='두 번째 원고')
    cards = app.refresh('U001', None)[1]
    assert cards.index('두 번째 원고') < cards.index('첫 번째 원고')


def test_acknowledge_with_dropdown_label(make):
    # 드롭다운에서 직접 고르면 표시 이름이 전달될 수 있다(allow_custom_value). 이름으로도 확인이 저장돼야 한다.
    b = make('한파 대비')
    label = f"한파 대비 · 테스트 · {b['id'][-6:]}"
    assert app.acknowledge(label, 'U001') == '확인 표시를 저장했습니다.'
    assert any(a['broadcast_id'] == b['id'] for a in storage.snapshot()['acks'])
