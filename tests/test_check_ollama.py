from scripts import check_ollama


def test_selection_report_never_counts_fallback_as_success(monkeypatch):
    calls = []
    def fake(question):
        i = len(calls)
        calls.append(question)
        expected = check_ollama.CASES[i][1]
        if i == 0:
            return {'message': {'content': '선택 없음'}}
        name = 'invalid_tool' if i == 1 else expected
        return {'message': {'tool_calls': [{'function': {'name': name, 'arguments': {'query': question}}}]}}
    monkeypatch.setattr(check_ollama.agent, 'select_tools', fake)
    report = check_ollama.evaluate()
    assert report['total'] == 12
    assert report['correct'] == 10
    assert report['no_tool'] == 1
    assert report['wrong_tool'] == 1
    assert report['fallback_used'] == 0
    assert report['errors'] == 0
