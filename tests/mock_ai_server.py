"""브라우저 검증 전용 mock 서버. 제품 실행 경로에서는 import하지 않는다."""
from pathlib import Path
import json
import os
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ai_runtime
import app
import config

config.AI_ENABLED = True
ai_runtime.start_warmup = lambda: None
ai_runtime.ready = lambda: True
ai_runtime.wait_ready = lambda: True
ai_runtime.status = lambda: 'AI 준비 완료 (브라우저 테스트 mock)'
gate = Path(os.environ['MOCK_GATE_DIR'])


def fake_chat(**kwargs):
    if kwargs.get('format') == 'json':
        return {'message': {'content': json.dumps({'easy_text': 'mock 방송 요약', 'suggested_level': 0})}}
    if kwargs.get('tools'):
        (gate / 'started').touch()
        deadline = time.monotonic() + 15
        while not (gate / 'release').exists():
            if time.monotonic() > deadline:
                raise TimeoutError('브라우저 테스트 해제 대기 초과')
            time.sleep(.05)
        return {'message': {'tool_calls': [{'function': {'name': 'get_broadcast', 'arguments': {'query': '단수'}}}]}}
    return {'message': {'content': 'mock 답변'}}


ai_runtime.chat = fake_chat
app.build_app().queue().launch(server_name='127.0.0.1', server_port=int(sys.argv[1]), share=False)
