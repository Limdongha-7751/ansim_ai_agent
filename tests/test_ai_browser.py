"""실제 브라우저 + mock AI. 실제 Ollama 통합 통과로 집계하지 않는다."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
import pytest
from test_browser import pages, preset

pytestmark = pytest.mark.integration


@pytest.fixture
def gate(tmp_path):
    return tmp_path


@pytest.fixture
def server(gate):
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    root = Path(__file__).resolve().parents[1]
    url = f'http://127.0.0.1:{port}'
    with (gate / 'server.log').open('w') as log:
        process = subprocess.Popen([sys.executable, 'tests/mock_ai_server.py', str(port)], cwd=root,
            stdout=log, stderr=log, env=os.environ | {'MOCK_GATE_DIR': str(gate),
            'DB_PATH': str(gate / 'db.json'), 'GRADIO_ANALYTICS_ENABLED': 'False'})
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(url, timeout=1).close()
                    break
                except OSError:
                    if process.poll() is not None:
                        pytest.fail((gate / 'server.log').read_text())
                    time.sleep(.1)
            else:
                pytest.fail('mock AI browser server timeout')
            yield url
        finally:
            (gate / 'release').touch()
            process.terminate()
            process.wait(timeout=10)


def test_ai_question_does_not_block_timer_or_erase_fields(pages, gate):
    from playwright.sync_api import expect
    admin, elder = pages
    question = '물은 몇 시에 다시 나와요?'
    elder.get_by_label('질의응답', exact=True).fill(question)
    elder.get_by_role('button', name='질문하기', exact=True).click()
    for _ in range(50):
        if (gate / 'started').exists():
            break
        elder.wait_for_timeout(100)
    assert (gate / 'started').exists()
    # LLM 응답을 의도적으로 대기시키는 동안 다른 세션에서 방송 등록.
    preset(admin, '단수')
    admin.get_by_role('button', name='방송 등록', exact=True).click()
    expect(elder.locator('.broadcast')).to_have_count(1)
    expect(elder.locator('.broadcast')).to_contain_text('mock 방송 요약')
    assert not (gate / 'release').exists()
    expect(elder.get_by_label('질의응답', exact=True)).to_have_value(question)
    (gate / 'release').touch()
    expect(elder.get_by_label('AI 답변', exact=True)).to_have_value('아직 복구 시각이 공지되지 않았어요.')
    expect(elder.get_by_text('get_broadcast', exact=False).first).to_be_visible()
    admin.get_by_role('button', name='+1분', exact=True).click()
    expect(elder.get_by_label('현재 시뮬레이션 시각', exact=True)).to_have_value(__import__('re').compile('.*08:01 KST'))
    expect(elder.get_by_label('AI 답변', exact=True)).to_have_value('아직 복구 시각이 공지되지 않았어요.')
    expect(elder.get_by_label('질의응답', exact=True)).to_have_value(question)
    expect(elder.get_by_text('get_broadcast', exact=False).first).to_be_visible()
