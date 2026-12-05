"""Colab의 실제 Ollama 도구 선택 평가. 보완 결과를 선택 성공에 포함하지 않는다."""
from pathlib import Path
import json
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent
import ai_runtime
import config
from agent import SYSTEM_PROMPT
from tools import get_broadcast, search_guide

CASES = [
    ('물은 몇 시에 다시 나와요?', 'get_broadcast'),
    ('단수는 언제 끝나요?', 'get_broadcast'),
    ('오늘 방송 뭐였어요?', 'get_broadcast'),
    ('우리 동도 물 끊겨요?', 'get_broadcast'),
    ('폭염 때는 어떻게 해야 해요?', 'search_guide'),
    ('더운 날 외출해도 되나요?', 'search_guide'),
    ('한파 대비는 어떻게 해야 해요?', 'search_guide'),
    ('추울 때 보일러 어떻게 해요?', 'search_guide'),
    ('수도 언제 고쳐져요?', 'get_broadcast'),
    ('정전 있대요?', 'get_broadcast'),
    ('불 나면 어디로 가요?', 'search_guide'),
    ('너무 추운데 뭐 조심해요?', 'search_guide'),
]


def evaluate():
    rows = []
    for question, expected in CASES:
        start = time.perf_counter()
        try:
            response = agent.select_tools(question)  # 앱과 동일한 SYSTEM_PROMPT, 두 함수 정의
            response = response.model_dump() if hasattr(response, 'model_dump') else response
            calls = response['message'].get('tool_calls') or []
            names = [call['function']['name'] for call in calls]
            outcome = 'correct' if names == [expected] else ('no_tool' if not names else 'wrong_tool')
            error = None
        except Exception as exc:
            names, outcome, error = [], 'error', str(exc)
        rows.append({'question': question, 'expected': expected, 'selected': names,
                     'outcome': outcome, 'seconds': time.perf_counter() - start, 'error': error})
    return {'model': config.LLM_MODEL, 'options': config.LLM_OPTIONS, 'keep_alive': config.KEEP_ALIVE,
            'total': len(rows), 'correct': sum(r['outcome'] == 'correct' for r in rows),
            'no_tool': sum(r['outcome'] == 'no_tool' for r in rows),
            'wrong_tool': sum(r['outcome'] == 'wrong_tool' for r in rows),
            'errors': sum(r['outcome'] == 'error' for r in rows), 'fallback_used': 0,
            'average_seconds': statistics.mean(r['seconds'] for r in rows),
            'maximum_seconds': max(r['seconds'] for r in rows), 'rows': rows}


def main():
    # 예열은 별도 측정한다. 일반 질문의 15초 타임아웃과 구분한다.
    started = time.perf_counter()
    if not ai_runtime.wait_ready():
        print(json.dumps({'status': 'error', 'model': config.LLM_MODEL,
                          'message': ai_runtime.status(), 'warmup_seconds': time.perf_counter() - started}, ensure_ascii=False, indent=2))
        return 1
    warmup_seconds = time.perf_counter() - started
    report = evaluate()
    report['warmup_seconds'] = warmup_seconds
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
