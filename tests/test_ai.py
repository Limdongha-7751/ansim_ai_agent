"""실모델이 아닌 mock 검증. 네트워크 대신 고정 응답·예외를 주입한다."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
from types import SimpleNamespace
import json
import pytest
import httpx
import ai_runtime
import agent
import app
import clock
import config
import graph
import notification
import rag
import storage
import tools


def call(name='get_broadcast', args=None):
    return {'message': {'tool_calls': [{'function': {'name': name, 'arguments': args if args is not None else {'query': '단수'}}}]}}


@pytest.fixture
def chat(monkeypatch):
    monkeypatch.setattr(ai_runtime, 'ready', lambda: True)
    def install(first, final='모델이 추측한 복구 시각은 12시입니다.'):
        responses = iter([first, {'message': {'content': final}}])
        seen = []
        def fake(**kwargs):
            seen.append(kwargs)
            return next(responses)
        monkeypatch.setattr(ai_runtime, 'chat', fake)
        return seen
    return install


def test_llm_tool_recovery_guard(make, chat):
    make('단수 안내', text='101동 단수, 복구 미정')
    seen = chat(call())
    result = agent.answer('물은 몇 시에 다시 나와요?', notification.USERS[0])
    assert result['answer'] == agent.NO_RECOVERY
    assert result['log'][0]['route'] == 'llm'
    assert result['log'][0]['result']['broadcast']['recovery_time'] is None
    assert result['sources'] == []
    assert seen[0]['messages'][0]['content'] == agent.SYSTEM_PROMPT
    assert seen[0]['tools'] == [tools.get_broadcast, tools.search_guide]
    assert seen[1]['messages'][-1]['role'] == 'tool'
    assert result['log'][0]['elapsed_seconds'] >= 0


@pytest.mark.parametrize('first', [
    {'message': {'content': '직접 답변'}},
    call('delete_all'), call(args={'user_id': 'U002', 'query': '단수'}),
    call(args={'query': 3}), call(args={}), call('search_guide'),
    {'message': {'tool_calls': call()['message']['tool_calls'] * 3}},
])
def test_fallback_invalid_or_missing_tool(first, make, chat):
    make('단수 안내', text='단수 안내')
    chat(first)
    result = agent.answer('단수는 언제 끝나요?', notification.USERS[0])
    assert result['log'][0]['route'] == 'fallback'
    assert result['log'][0]['tool'] == 'get_broadcast'
    assert result['answer'] == agent.NO_RECOVERY


def test_guide_no_match_fixed(chat, monkeypatch):
    chat(call('search_guide', {'query': '폭염'}), '임의 행동요령 https://invented.invalid')
    monkeypatch.setattr(rag, 'search', lambda q: [])
    result = agent.answer('폭염 때는 어떻게 해요?', notification.USERS[0])
    assert result['answer'] == agent.NO_GUIDE
    assert result['sources'] == []


def test_guide_answer_is_only_retrieved_data(chat, monkeypatch):
    chat(call('search_guide', {'query': '폭염'}), '근거 없는 모델 행동요령 https://invented.invalid')
    monkeypatch.setattr(rag, 'search', lambda q: [{'text': '테스트 문서 발췌', 'source_url': 'https://example.invalid/fixture'}])
    result = agent.answer('폭염 대처?', notification.USERS[0])
    assert result['answer'] == agent.GUIDE_HEADER + '\n• 테스트 문서 발췌'
    assert result['sources'] == ['https://example.invalid/fixture']
    assert result['log'][0]['sources'] == result['sources']


@pytest.mark.parametrize('exc', [ConnectionError('연결 실패'), httpx.ReadTimeout('시간 초과')])
def test_agent_errors(exc, monkeypatch):
    monkeypatch.setattr(ai_runtime, 'ready', lambda: True)
    def fail(**kwargs):
        raise exc
    monkeypatch.setattr(ai_runtime, 'chat', fail)
    result = agent.answer('단수 언제?', notification.USERS[0])
    assert result['status'] == 'error'
    assert result['log'][-1]['route'] == 'error'


def test_unknown_question_no_tool(chat):
    chat({'message': {'content': '도구 없음'}})
    result = agent.answer('노래해줘', notification.USERS[0])
    assert result['status'] == 'unavailable'
    assert result['answer'] == '방송이나 안전 행동요령에 대해 물어봐 주세요.'


def test_two_tool_limit(chat, make, monkeypatch):
    make('단수 안내', text='단수')
    count = []
    actual = tools.get_broadcast
    monkeypatch.setattr(tools, 'get_broadcast', lambda query: (count.append(query), actual(query))[1])
    first = call()
    first['message']['tool_calls'] *= 2
    chat(first)
    result = agent.answer('단수 언제 끝나요?', notification.USERS[0])
    assert len(count) == 2
    assert len(result['log']) == 2


def test_context_isolation_and_specific_absence(make):
    one = make('단수 안내', '101동', '101동 단수')
    two = make('단수 안내', '102동', '102동 단수')
    def lookup(user):
        with tools.user_context(user):
            return tools.get_broadcast('단수')['broadcast']['id']
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lookup, notification.USERS)) == [one['id'], two['id']]
    with tools.user_context(notification.USERS[0]):
        assert tools.get_broadcast('정전 있대요?') == {'found': False}
        assert tools.get_broadcast('오늘 방송 뭐였어요?')['broadcast']['id'] == one['id']
    with pytest.raises(ValueError):
        tools.get_broadcast('단수')


@pytest.fixture
def graph_chat(monkeypatch):
    monkeypatch.setattr(ai_runtime, 'wait_ready', lambda: True)
    def install(content):
        monkeypatch.setattr(ai_runtime, 'chat', lambda **kw: {'message': {'content': content}})
    return install


def test_graph_emergency_no_model(make, monkeypatch, tmp_path):
    b = make('실제 화재', text='실제 화재')
    def forbidden(*a, **kw):
        pytest.fail('긴급 방송에서 모델 호출')
    monkeypatch.setattr(ai_runtime, 'chat', forbidden)
    monkeypatch.setattr(ai_runtime, 'wait_ready', forbidden)
    # 공식 자료 유무와 무관하게 '긴급 경로에서 모델 미호출'을 검증하기 위해 미검증 템플릿으로 격리한다.
    from test_app import _unverified_copy
    import config
    monkeypatch.setattr(config, 'FIRE_GUIDE_PATH', _unverified_copy(tmp_path))
    result = graph.run_graph(b['id'])
    assert result['graph_path'] == ['classify', 'emergency', 'output']
    assert '미검증' in result['guide_status']


@pytest.mark.parametrize('initial,suggested,expected,path', [
    ('한파 대비', 0, 2, ['classify', 'summarize', 'recheck', 'rag', 'output']),
    ('폭염 안내', 3, 3, ['classify', 'summarize', 'recheck', 'emergency', 'output']),
    ('생활 안내', 0, 0, ['classify', 'summarize', 'recheck', 'output']),
])
def test_graph_routes(make, graph_chat, initial, suggested, expected, path):
    b = make(initial)
    graph_chat(json.dumps({'easy_text': '쉬운 원고', 'suggested_level': suggested}))
    result = graph.run_graph(b['id'])
    assert result['graph_path'] == path
    assert storage.get_broadcast(b['id'])['final_level'] == expected
    if expected == 3:
        assert storage.get_broadcast(b['id'])['ack_deadline'] is None


@pytest.mark.parametrize('content,easy', [
    ('not JSON', None), ('[]', None),
    ('{"easy_text":"쉬운 원고", "suggested_level":99}', '쉬운 원고'),
    ('{"easy_text":"쉬운 원고", "suggested_level":true}', '쉬운 원고'),
])
def test_graph_bad_json_or_level(make, graph_chat, content, easy):
    b = make('폭염 안내')
    graph_chat(content)
    result = graph.run_graph(b['id'])
    assert result['easy_text'] == easy
    assert storage.get_broadcast(b['id'])['final_level'] == 1


def test_graph_reset_while_model_pending(make, monkeypatch):
    b = make('생활 안내')
    entered, release = Event(), Event()
    monkeypatch.setattr(ai_runtime, 'wait_ready', lambda: True)
    def slow(**kw):
        entered.set()
        assert release.wait(3)
        return {'message': {'content': '{"easy_text":"오래된 결과", "suggested_level":3}'}}
    monkeypatch.setattr(ai_runtime, 'chat', slow)
    results = []
    thread = Thread(target=lambda: results.append(graph.run_graph(b['id'])))
    thread.start()
    assert entered.wait(2)
    # 모델 대기 중에도 공유 잠금을 얻을 수 있고 초기화·새 등록이 완료되어야 한다.
    try:
        assert storage.LOCK.acquire(timeout=1)
        storage.LOCK.release()
        storage.reset_all()
        new = make('생활 안내', text='새 방송')
    finally:
        release.set()
        thread.join(3)
    assert not thread.is_alive()
    assert results[0]['persisted'] is False
    assert [x['id'] for x in storage.list_broadcasts()] == [new['id']]
    assert storage.get_broadcast(new['id'])['final_level'] == 0


def test_register_does_not_wait_for_graph(monkeypatch):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    entered, release = Event(), Event()
    def slow(_):
        entered.set()
        assert release.wait(3)
    monkeypatch.setattr(graph, 'run_graph', slow)
    try:
        assert '등록 완료' in app.register('생활 안내', '101동', clock.get_sim_time().isoformat(), '', '원고')
        assert entered.wait(1)
        assert not release.is_set()
        assert '쉬운 안내 준비 중' in app.refresh('U001', None)[1]
    finally:
        release.set()


def test_fire_branch_specific_verified_material(tmp_path, monkeypatch):
    p = tmp_path / 'fire.json'
    p.write_text(json.dumps({'own_home_fire': {'escape_options': {
        '가능': {'verified': True, 'text': '테스트 가능 분기', 'source_url': 'https://example.invalid/a'},
        '불가능': {'verified': True, 'text': '테스트 불가능 분기', 'source_url': 'https://example.invalid/b'},
        '모름': {'verified': False, 'text': None, 'source_url': None}}}}))
    monkeypatch.setattr(config, 'FIRE_GUIDE_PATH', p)
    assert '테스트 가능 분기' in app.fire_guide('우리 집에서 불이 났어요.', '가능')
    assert '테스트 불가능 분기' in app.fire_guide('우리 집에서 불이 났어요.', '불가능')
    assert '미검증' in app.fire_guide('우리 집에서 불이 났어요.', '모름')


def test_warmup_once_and_settings(monkeypatch):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    monkeypatch.setattr(ai_runtime, '_state', 'not_started')
    done = Event()
    monkeypatch.setattr(ai_runtime, '_done', done)
    calls = []
    def fake_client(timeout=None):
        calls.append(timeout)
        return SimpleNamespace(chat=lambda **kw: calls.append(kw))
    monkeypatch.setattr(ai_runtime, 'client', fake_client)
    ai_runtime.start_warmup()
    assert done.wait(2)
    ai_runtime.start_warmup()
    # 예열은 1회만: LLM chat 호출 1건(임베딩 예열용 client 생성은 별도로 허용)
    assert sum(isinstance(c, dict) for c in calls) == 1
    assert calls[0] == 300
    assert calls[1]['keep_alive'] == -1
    assert calls[1]['options'] == {'temperature': 0}
    assert ai_runtime.ready()


def test_warmup_failure_and_question_guard(monkeypatch):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    monkeypatch.setattr(ai_runtime, '_state', 'not_started')
    monkeypatch.setattr(ai_runtime, '_done', Event())
    def fail(**kw):
        raise ConnectionError('no server')
    monkeypatch.setattr(ai_runtime, 'client', lambda timeout=None: SimpleNamespace(chat=fail))
    ai_runtime._warmup()
    assert 'AI 사용 불가' in ai_runtime.status()
    assert agent.answer('단수', notification.USERS[0])['status'] == 'error'


def test_question_during_warmup(monkeypatch):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    monkeypatch.setattr(ai_runtime, '_state', 'warming')
    assert agent.answer('단수', notification.USERS[0])['status'] == 'warming'


def test_ordinary_chat_timeout_and_fixed_options(monkeypatch):
    original_client = ai_runtime.client
    captured = []
    monkeypatch.setattr(ai_runtime, 'client', lambda: SimpleNamespace(chat=lambda **kw: captured.append(kw)))
    ai_runtime.chat(messages=[])
    assert captured[0]['model'] == 'qwen2.5:7b'
    assert captured[0]['options'] == {'temperature': 0}
    assert captured[0]['keep_alive'] == -1
    monkeypatch.setattr(ai_runtime.ollama, 'Client', lambda **kw: kw)
    assert original_client()['timeout'] == config.LLM_TIMEOUT
    assert original_client(300)['timeout'] == 300


@pytest.mark.parametrize('question,expected', [
    ('화재 대피 훈련 몇시에 하나요', 'get_broadcast'),   # 시연 중 발견: 재난 단어 + 일정 질문
    ('한파는 언제 끝나요?', 'get_broadcast'),
    ('물은 몇 시에 다시 나와요?', 'get_broadcast'),
    ('불 나면 어디로 가요?', 'search_guide'),
    ('폭염 때는 어떻게 해야 해요?', 'search_guide'),
])
def test_schedule_questions_prefer_broadcast(question, expected):
    assert tools.expected_tool(question) == expected


def test_drill_question_finds_drill_not_real_fire(make):
    make('실제 화재', text='지금 101동에서 화재가 발생했습니다.')
    make('화재 대피 훈련', text='오후 2시에 화재 대피 훈련을 합니다.')
    with tools.user_context(notification.USERS[0]):
        result = tools.get_broadcast('화재 대피 훈련 몇시에 하나요')
    assert result['found'] and result['broadcast']['type'] == '화재 대피 훈련'
