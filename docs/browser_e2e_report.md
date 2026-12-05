# 브라우저 종단 검증 — 2026-12-05 KST

기준 main: `da5e87e`, 작업 브랜치: `test/browser-e2e`.
Python 3.12.14 / Gradio 5.49.1 / Chromium `/usr/bin/chromium`.
모든 앱은 `AI_ENABLED=0`, 격리된 임시 JSON DB로 실행했다. 실제 Ollama/LLM 응답은 **미검증(범위 제외)**이다. 기존 mock AI 통합 테스트의 통과를 실제 LLM 검증으로 해석하지 않는다.

## 명령과 결과

명령의 `python`은 저장소 `.venv/bin/python`이다.

```bash
AI_ENABLED=0 python -m pytest -m "not llm and not integration" -v
AI_ENABLED=0 CHROMIUM_PATH=/usr/bin/chromium python -m pytest -m integration -v
CHROMIUM_PATH=/usr/bin/chromium python scripts/e2e_scenes.py
```

| 실행 | 통과 | 실패 | 선택 제외 | 로그 |
|---|---:|---:|---:|---|
| 수정 전 일반 테스트 | 123 | 0 | 11 | [원본](e2e/logs/e2e-baseline-unit.txt) |
| 수정 전 통합 테스트 | 6 | 0 | 128 | [원본](e2e/logs/e2e-baseline-integration.txt) |
| 기존 시나리오 스크립트 | 20 | 0 | — | [원본](e2e/logs/e2e-baseline-scenes.txt) |
| 추가 후 일반 테스트 | 123 | 0 | 19 | [원본](e2e/logs/e2e-final-unit.txt) |
| 추가 후 통합 테스트 | 12 | 2 | 128 | [원본](e2e/logs/e2e-final-integration.txt) |
| 최종 시나리오 재실행 | 20 | 0 | — | [원본](e2e/logs/e2e-final-scenes.txt) |

최종 pytest 합계: **135 통과 / 2 실패 / 5 미실행(실제 LLM, 범위 제외)**.

선택 제외 수는 명령별로 중복되므로 합산하지 않는다. pytest 전체 수는 142개이며, 실제 LLM 표시 테스트 5개는 실행하지 않았다. 기존 테스트는 삭제하거나 변경하지 않았다. LangChain의 `allowed_objects` 기본값 변경 예정 경고가 각 pytest 실행에 1개 있다.

## 두 창 직접 조작과 추가 자동 검증

관리사무소와 어르신을 서로 다른 Chromium 창으로 열어 직접 클릭했다. 두 세션에서 동일한 테스트 DB를 공유했다. 아래 경로는 이 보고서 기준 상대 경로다.

| 번호 | 판정 | 관찰 / 실측값 | 스크린샷 |
|---|---|---|---|
| 1 | PASS(정밀 자동 측정) | 브라우저 클릭 이벤트→다른 세션 DOM 생성: 최종 0.266 / 0.550 / 0.367초 (3/3 < 2초); 앞선 실행 0.243 / 0.531 / 0.334초. 직접 원격 클릭부터 관찰까지는 3.503초였으며 원격 도구 왕복 시간이 포함된다. 이를 앱 지연으로 단정하지 않는다. | [직접](e2e/manual/01-auto-refresh.jpg), [정밀 측정](e2e/automated/01-refresh-latency.png), [수치](e2e/automated/01-refresh-latency.json) |
| 2 | **FAIL** | 단수 1건에서 목록을 연 채 한파 등록. 카드 2개로 갱신되지만 열린 목록은 기존 단수 1개만 표시. `aria-expanded=true`, 오류 팝업은 관찰되지 않음. | [직접](e2e/manual/02-open-dropdown-new-broadcast.jpg), [회귀 테스트](e2e/automated/02-open-dropdown.png) |
| 3 | PASS | 102동 사용자에게 101동 방송 카드가 '우리 집에는 해당 없음'으로 표시되고 확인 목록은 비어 있음. 확인 버튼은 '확인할 방송이 없습니다.' 반환. | [직접](e2e/manual/03-nontarget-ack.jpg) |
| 4 | PASS | 실제 화재·단수 동시 존재 시 3등급 긴급 카드가 첫 번째. 자동 테스트에서도 두 카드 순서 검증. | [직접](e2e/manual/04-emergency-first.jpg) |
| 5 | PASS | 전체 대상 한파에서 101동만 확인, 30분 뒤 이안심(102동) 알림 정확히 1건. | [직접](e2e/manual/05-only-102-alert.jpg), [자동](e2e/automated/05-only-102-alert.png) |
| 6 | PASS | 초기화 연속 3회 후 카드 0·알림 0·오류 팝업 0. | [직접](e2e/manual/06-triple-reset.jpg), [자동](e2e/automated/06-triple-reset.png) |
| 7 | **FAIL(문구 변경 조건)** | 12조합 모두 출처 표시, '미검증' 없음. 원문 매핑은 맞지만 연기 없음/상황 모름에서 가능·불가능·모름 문구가 동일함. 전체 고유 문구는 6개. | [12개 직접 기록/파일명](e2e/manual/fire-combinations.json), [예시](e2e/manual/07-fire-3-1.jpg) |
| 8 | PASS | 두 모드 일반 글자 `rgb(23,44,56)`/배경 `rgb(255,255,255)`, 대비 14.44:1. 긴급 글자 `rgb(90,13,20)`/배경 `rgb(255,244,244)`, 대비 12.98:1. | [직접 light](e2e/manual/08-light.jpg), [직접 dark](e2e/manual/08-dark.jpg), [계산값](e2e/automated/08-09-dark-1280.json) |
| 9 | PASS(정확한 800px는 자동) | 1280px 3열, 800px 2열+보호자 아래 줄. scrollWidth 각각 1280/800. 등록·확인·초기화 버튼 스크롤 후 클릭 가능성 및 가로 경계 검사 통과. 직접 창은 1280px와 790px로 확인했으며 정확한 800px 직접 조작은 미검증. | [직접 1280](e2e/manual/09-1280.jpg), [직접 790](e2e/manual/09-790-buttons.jpg), [정확한 800](e2e/automated/08-09-light-800.png), [배치 수치](e2e/automated/08-09-light-800.json) |

9항목 기준 PASS 7 / FAIL 2. 단, 1번의 2초 판정과 9번의 정확한 800px 판정은 자동 측정으로 보완했으며 직접 조작만으로 모두 통과했다고 보고하지 않는다. 800px에서도 반드시 3열을 유지해야 한다는 뜻이라면 현재는 해당 조건을 충족하지 않는다. 여기서는 반응형 줄바꿈을 허용하고 겹침·가로 넘침·버튼 가림을 검사했다.

## 실패 재현 및 수정하지 않은 이유

### 열린 드롭다운 목록 누락

1. 초기화 → 관리사무소에서 단수 등록.
2. 어르신 창의 '확인할 방송' 목록을 열고 그대로 유지.
3. 관리사무소에서 한파 등록.
4. 카드 2개가 보여도 열린 목록에는 단수만 남음.

Gradio 5.49.1 `Dropdown.svelte`는 선택지 변경 시 `handle_filter(choices, input_text)`를 적용한다. 선택한 방송 표시 이름이 `input_text`에 남아 새 선택지를 제외한다. 서버 갱신에서 동일 선택값을 생략하는 최소 변경을 시험했지만 회귀 테스트는 계속 실패했고, 효과 없는 변경은 되돌렸다. 안전한 해결에는 Gradio 컴포넌트의 검색/선택 동작 조정과 초기화 직후 오래된 선택값 처리까지 함께 검증해야 한다. 임의 선택 해제, 검색 기능 제거, 의존성 교체나 배포 파일 직접 수정을 넣지 않았다. **미해결 버그이며 실패 테스트를 그대로 유지한다.**

### 화재 안내 문구 동일

상황을 '다른 곳에서 불이 났고 연기가 들어오지 않아요.' 또는 '상황을 잘 모르겠어요.'로 놓고 대피 가능 여부 3개를 순서대로 클릭하면 같은 문구가 나온다. 이는 저장된 `data/fire_guide.json`의 원문이 실제로 동일하기 때문이다. 표시 매핑 오류가 아니므로 테스트를 맞추려고 안전자료를 임의로 작성하거나 수정하지 않았다. 공식 문서의 진위/최신성을 재조사한 작업은 아니며, 저장된 검증 표시와 출처의 화면 출력을 검사했다.

## 변경 및 개발 기록

- 앱/안전자료/의존성 변경 없음. 새 기능·디자인 변경·리팩터링 없음.
- `tests/test_browser.py`: 기존 5개 유지, 신규 8개(매개변수 확장 포함) 추가. 열린 목록, 브라우저 시계 3회 측정, 전체 한파 확인/3회 초기화, 12개 화재 조합, 테마×너비 4개 검사와 PNG/JSON 증거 저장.
- 신규 테스트 작성 중 화재 안내 `.prose`가 중첩 요소 2개를 선택하는 오류가 발생하여 실제 Markdown 컨테이너의 `data-testid`로 한정했다. 검사 조건은 완화하지 않았다. 최종 실패는 아래 최종 로그 기준으로 보고한다.
- 스크린샷: `docs/e2e/manual/`, `docs/e2e/automated/`, 기존 20항목은 `docs/e2e/`.
- 원본 출력: `docs/e2e/logs/`. 실패 재현 로그도 보존.
- 실제 LLM 응답, 모델 품질은 검증하지 않았다.
