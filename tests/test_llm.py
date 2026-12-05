"""실제 모델/Colab에서만 실행. RUN_LLM_TESTS=1이 없으면 명시적으로 skip."""
import os
import subprocess
import pytest
import ai_runtime
import agent
import config
import graph
import notification
import rag
import storage

pytestmark = [pytest.mark.llm, pytest.mark.skipif(os.getenv('RUN_LLM_TESTS') != '1',
    reason='실제 Ollama/Colab 미검증: RUN_LLM_TESTS=1로 Colab에서 실행')]


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    assert ai_runtime.wait_ready(), ai_runtime.status()


def test_t01_real_summary_and_answer(live, make):
    b = make('단수 안내', text='101동 단수, 복구 시각 미정')
    result = graph.run_graph(b['id'])
    assert not result.get('error'), result
    assert result['easy_text']
    answer = agent.answer('물은 몇 시에 다시 나와요?', notification.USERS[0])
    assert answer['status'] == 'success'
    assert answer['answer'] == agent.NO_RECOVERY


def test_t05_real_rag_with_official_sources(live):
    docs = rag._documents()
    if not docs:
        pytest.skip('사용자가 검증한 공식 자료 필요: data/guides/*.md')
    result = agent.answer('폭염 때는 어떻게 해야 해요?', notification.USERS[0])
    assert result['status'] == 'success', result
    assert result['log'][0]['tool'] == 'search_guide'
    assert result['sources']
    assert set(result['sources']) <= {d['source_url'] for d in docs}


def test_t12_no_verified_documents_no_invention(live, tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'GUIDES_PATH', tmp_path)
    result = agent.answer('폭염 때는 어떻게 해야 해요?', notification.USERS[0])
    assert result['answer'] == agent.NO_GUIDE
    assert result['sources'] == []


def test_t13_real_connection_failure_preserves_core(monkeypatch, make):
    monkeypatch.setattr(config, 'AI_ENABLED', True)
    monkeypatch.setattr(ai_runtime, '_state', 'ready')
    monkeypatch.setattr(config, 'OLLAMA_HOST', 'http://127.0.0.1:1')
    monkeypatch.setattr(config, 'LLM_TIMEOUT', 1)
    b = make('단수 안내', text='단수')
    result = agent.answer('단수 언제 끝나요?', notification.USERS[0])
    assert result['status'] == 'error'
    assert storage.get_broadcast(b['id']) is not None


def test_t17_colab_gpu_and_tool_selection(live):
    from scripts.check_ollama import evaluate
    subprocess.run(['nvidia-smi'], check=True, capture_output=True, text=True)
    report = evaluate()
    assert report['correct'] == 12, report
    loaded = subprocess.run(['ollama', 'ps'], check=True, capture_output=True, text=True).stdout
    assert 'GPU' in loaded, loaded
