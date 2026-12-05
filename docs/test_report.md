# 실제 테스트 보고서

환경: Python 3.12.14, Gradio 5.49.1, FastAPI 0.115.14, pytest 8.4.2, Playwright 1.65.3, Linux Chromium headless. 테스트는 임시 JSON을 사용합니다.

## 실행 명령과 결과

```bash
python -m pip install -r requirements.txt
python -m pytest -m "not llm and not integration" -v
python -m pip install -r requirements-dev.txt
CHROMIUM_PATH=/usr/bin/chromium python -m pytest -m integration -v -s
python -m pytest -v -s
python -m pip check
```

- Phase 1: `41 passed in 0.56s` (phase1-test-output.txt)
- Phase 2 핵심·콜백: `53 passed, 5 deselected in 2.47s` (phase2-unit-test-output.txt)
- 실제 브라우저: `5 passed, 53 deselected in 37.33s` (browser-test-output.txt)
- 의존성 검사: `No broken requirements found.`
- 최종 전체 결과: **58 passed in 34.34s** / 실패 0 / 작성 테스트 미실행 0 (all-test-output.txt).

선택 해제(deselected)는 다른 명령에서 실행한 테스트이며 미검증/실패가 아닙니다. 핵심 41개는 Phase 2의 53개에 포함되므로 합산하지 않습니다. 총 작성 테스트는 58개(핵심 41, 콜백/인터페이스 12, 브라우저 5)입니다.

브라우저는 테스트가 임시 DB의 별도 서버를 자동 실행합니다. Chromium 경로는 CHROMIUM_PATH로 설정합니다. 개발 의존성 설치 후 해당 브라우저가 없는 환경은 별도 설치가 필요합니다. 기본 단위 테스트에는 Chromium이 필요하지 않습니다. requirements-lock.txt는 이 환경의 전체 개발 의존성 스냅샷입니다.

## 실측과 검증

- 등록 클릭부터 별도 브라우저 카드 표시까지 개별 실행 0.327초, 최종 전체 실행 0.333초 (각 1회 측정, 평균/최악 지연 보장 아님).
- 101동과 102동의 세션별 사용자 선택 분리, 전체 동 대상 판정.
- 복구 시각 null → 화면 미정, 원고 HTML 이스케이프.
- 정상 화재 훈련 0등급 / 실제 화재 3등급 및 긴급 화면 우선.
- 확인 후 30분 알림 0건 / 미확인 29분 0건 / 30분 1건 / 추가 이동·새로고침 후 1건.
- 초기화 후 카드·확인·알림·시계 초기화.
- 10개 스레드의 100개 방송 등록, 동시 알림/확인 요청 각 100회 검증.
- 잘못된 시각·위험도·대상 동 거부, 손상된 JSON 보존.
- 브라우저 긴급 화면 캡처: emergency-ui.png. 시각 검토도 수행.

## 기존 명세 T01~T21 매핑

| 항목 | 상태 | 근거/범위 |
|---|---|---|
| T01~T04 | PASS | 브라우저 자동 갱신, 동 구분, 복구 null |
| T05 | NOT TESTED | 실제 RAG/출처 제공은 Phase 3 |
| T06~T11 | PASS | 훈련/실화재, 등급 상향, 확인·알림·중복 방지 |
| T12 | NOT TESTED | 실제 RAG 실패 처리는 Phase 3 |
| T13 | NOT TESTED | Ollama 실제 연결 장애 주입 없음. LLM 없는 기본 작동은 검증 |
| T14~T16 | PASS | 실제 상황/교육/점검 규칙, 29분 경계값 |
| T17 | NOT TESTED | Colab GPU 전체 실행 제외 |
| T18~T21 | PASS | 전체 대상, 기한 생성, 초기화, 3등급 기한 해제 |

기존 요구사항 ID 기준: PASS 17 / FAIL 0 / NOT TESTED 4. 이는 pytest 개수와 다른 분류이며 합산하지 않습니다. 실제 모델·벡터 임베딩·Function Calling·LangGraph·모델별 20문항·AI 요청 중 초기화·Colab은 이번 범위 밖입니다. AI mock 통과를 실제 AI 실행으로 주장하지 않습니다.

## 발견한 실패와 수정

1. 설치 완료 전 pytest 호출: `No module named pytest`. 설치 완료 후 재실행.
2. 서버 시작: FastAPI telemetry API 불일치, HTTP 500. fastapi==0.115.14 고정 후 정상.
3. 첫 브라우저 실행: dropdown의 combobox 선택자 오류. 실패 1건 후 중단; listbox로 수정.
4. 두 번째 브라우저 실행: 기본 선택 단수의 change 이벤트 미발생. 실패 1건; value=None 및 select로 수정.
5. 외부 Google Font 인증 오류: 시스템 폰트로 변경.
6. 같은 시뮬레이션 시각의 카드 순서: 역등록 순서를 보존하도록 정렬 보완, 회귀 테스트 추가.

실패 당시 출력은 initial-server-error.txt, initial-browser-test-output.txt, second-browser-test-output.txt에 보존했습니다. 테스트를 삭제하지 않았습니다.

## 남은 제한

공식 안전자료 미확보, 실제 안전 행동요령 미제공. 단일 프로세스 시연용이며 다중 worker 미지원. 서버 재시작 시 시계는 당일 08:00으로 재설정되므로 기존 데이터를 시연하기 전 초기화 필요. GitHub 원격 내용 확인·병합·push는 인증 실패로 미수행. 다른 브라우저·모바일 기기 실측은 별도로 수행하지 않았습니다.

## 외부 리뷰 수정 검증 — 기준 6b9cbf5 / PR #1

이 절은 위 최초 구현 검증 이후의 최신 결과입니다.

| 입력 | 수정 전 | 수정 후 | 기대 |
|---|---:|---:|---:|
| 생활 안내 + 101동 한 가정에서 화재가 발생했습니다. | 0 | 3 | 3 |
| 생활 안내 + 화재가 발생했습니다. 훈련 아닙니다. | 0 | 3 | 3 |
| 화재 대피 훈련 + 오후 2시 훈련입니다. 실제 화재가 아닙니다. | 3 | 0 | 0 |

실제 명령:
```bash
.venv/bin/python -m pytest tests/test_safety_regressions.py -v
.venv/bin/python -m pytest tests/test_safety_regressions.py tests/test_core.py -v
.venv/bin/python -m pytest -v -s
```

- 수정 전 제보 3건: 0 통과 / 3 실패. 구현 변경 전에 재현.
- 중간 핵심 검증: 58 passed in 0.57s. 이후 부정 연결 표현 검증 1건을 추가.
- 최종 전체: **76 passed in 37.44s**, 실패 **0**, 미검증/skip **0**. 기존 58개 전부와 신규 18개 포함.
- Chromium 브라우저 5개 모두 재실행·통과, 자동 갱신 0.830초 실측.
- 기존 위험도 하향 방지 테스트도 재실행·통과. 관리자 실제 화재 유형은 부정 원고에도 3등급 유지.
- 부정 표현과 독립 발생 신호의 순서/동일 문장, 교육 중 실제 화재, 가정 구절과 실제 화재의 공존을 검증.
- 수정 범위: safety.py와 신규 회귀 테스트 및 개발/테스트 기록 2개. 기존 테스트 삭제/수정 없음.
- Phase 3는 시작하지 않았으며, 기존 명세의 AI·Colab 관련 4개 NOT TESTED는 여전히 범위 밖입니다. 위 76개 테스트 개수와 합산하지 않습니다.
- 제한된 규칙 기반 분류이며 모든 한국어 부정·인용 표현을 해석하는 자연어 모델은 아닙니다.

### 수정 전 실패 원문

```text
============================= test session starts ==============================
platform linux -- Python 3.12.14, pytest-8.4.2, pluggy-1.7.0 -- /workspace/ansim_ai_agent/.venv/bin/python
cachedir: .pytest_cache
rootdir: /workspace/ansim_ai_agent
configfile: pytest.ini
plugins: anyio-4.16.0
collecting ... collected 3 items

tests/test_safety_regressions.py::test_review_regressions[household-fire] FAILED [ 33%]
tests/test_safety_regressions.py::test_review_regressions[drill-denial-without-particle] FAILED [ 66%]
tests/test_safety_regressions.py::test_review_regressions[actual-fire-negated] FAILED [100%]

=================================== FAILURES ===================================
___________________ test_review_regressions[household-fire] ____________________

kind = '생활 안내', text = '101동 한 가정에서 화재가 발생했습니다.', expected = 3

    @pytest.mark.parametrize('kind,text,expected', [
        ('생활 안내', '101동 한 가정에서 화재가 발생했습니다.', 3),
        ('생활 안내', '화재가 발생했습니다. 훈련 아닙니다.', 3),
        ('화재 대피 훈련', '오후 2시 훈련입니다. 실제 화재가 아닙니다.', 0),
    ], ids=['household-fire', 'drill-denial-without-particle', 'actual-fire-negated'])
    def test_review_regressions(kind, text, expected):
>       assert classify_level(kind, text) == expected
E       AssertionError: assert 0 == 3
E        +  where 0 = classify_level('생활 안내', '101동 한 가정에서 화재가 발생했습니다.')

tests/test_safety_regressions.py:12: AssertionError
____________ test_review_regressions[drill-denial-without-particle] ____________

kind = '생활 안내', text = '화재가 발생했습니다. 훈련 아닙니다.', expected = 3

    @pytest.mark.parametrize('kind,text,expected', [
        ('생활 안내', '101동 한 가정에서 화재가 발생했습니다.', 3),
        ('생활 안내', '화재가 발생했습니다. 훈련 아닙니다.', 3),
        ('화재 대피 훈련', '오후 2시 훈련입니다. 실제 화재가 아닙니다.', 0),
    ], ids=['household-fire', 'drill-denial-without-particle', 'actual-fire-negated'])
    def test_review_regressions(kind, text, expected):
>       assert classify_level(kind, text) == expected
E       AssertionError: assert 0 == 3
E        +  where 0 = classify_level('생활 안내', '화재가 발생했습니다. 훈련 아닙니다.')

tests/test_safety_regressions.py:12: AssertionError
_________________ test_review_regressions[actual-fire-negated] _________________

kind = '화재 대피 훈련', text = '오후 2시 훈련입니다. 실제 화재가 아닙니다.', expected = 0

    @pytest.mark.parametrize('kind,text,expected', [
        ('생활 안내', '101동 한 가정에서 화재가 발생했습니다.', 3),
        ('생활 안내', '화재가 발생했습니다. 훈련 아닙니다.', 3),
        ('화재 대피 훈련', '오후 2시 훈련입니다. 실제 화재가 아닙니다.', 0),
    ], ids=['household-fire', 'drill-denial-without-particle', 'actual-fire-negated'])
    def test_review_regressions(kind, text, expected):
>       assert classify_level(kind, text) == expected
E       AssertionError: assert 3 == 0
E        +  where 3 = classify_level('화재 대피 훈련', '오후 2시 훈련입니다. 실제 화재가 아닙니다.')

tests/test_safety_regressions.py:12: AssertionError
=========================== short test summary info ============================
FAILED tests/test_safety_regressions.py::test_review_regressions[household-fire]
FAILED tests/test_safety_regressions.py::test_review_regressions[drill-denial-without-particle]
FAILED tests/test_safety_regressions.py::test_review_regressions[actual-fire-negated]
============================== 3 failed in 0.04s ===============================
```

### 수정 후 전체 실행 원문

```text
============================= test session starts ==============================
platform linux -- Python 3.12.14, pytest-8.4.2, pluggy-1.7.0 -- /workspace/ansim_ai_agent/.venv/bin/python
cachedir: .pytest_cache
rootdir: /workspace/ansim_ai_agent
configfile: pytest.ini
plugins: anyio-4.16.0
collecting ... collected 76 items

tests/test_app.py::test_card_and_target PASSED
tests/test_app.py::test_urgent_priority PASSED
tests/test_app.py::test_gas_not_fire_panel PASSED
tests/test_app.py::test_timer_notification PASSED
tests/test_app.py::test_ack_ui PASSED
tests/test_app.py::test_no_fake_ai PASSED
tests/test_app.py::test_unverified_guides[\uc6b0\ub9ac \uc9d1\uc5d0\uc11c \ubd88\uc774 \ub0ac\uc5b4\uc694.] PASSED
tests/test_app.py::test_unverified_guides[\ub2e4\ub978 \uacf3\uc5d0\uc11c \ubd88\uc774 \ub0ac\uace0 \uc5f0\uae30\uac00 \ub4e4\uc5b4\uc640\uc694.] PASSED
tests/test_app.py::test_unverified_guides[\ub2e4\ub978 \uacf3\uc5d0\uc11c \ubd88\uc774 \ub0ac\uace0 \uc5f0\uae30\uac00 \ub4e4\uc5b4\uc624\uc9c0 \uc54a\uc544\uc694.] PASSED
tests/test_app.py::test_unverified_guides[\uc0c1\ud669\uc744 \uc798 \ubaa8\ub974\uaca0\uc5b4\uc694.] PASSED
tests/test_app.py::test_registration PASSED
tests/test_app.py::test_newest_first_same_sim_time PASSED
tests/test_browser.py::test_browser_auto_refresh_and_sessions
자동 갱신 측정: 0.830초 (등록 클릭→별도 세션 카드)
PASSED
tests/test_browser.py::test_browser_ack_and_reset PASSED
tests/test_browser.py::test_browser_alert_boundary PASSED
tests/test_browser.py::test_browser_fire_drill_and_emergency PASSED
tests/test_browser.py::test_browser_all_buildings PASSED
tests/test_core.py::test_classify[\uc2e4\uc81c \ud654\uc7ac-\ud654\uc7ac-3] PASSED
tests/test_core.py::test_classify[\ud654\uc7ac \ub300\ud53c \ud6c8\ub828-\uc624\ud6c4 2\uc2dc\uc5d0 \ud654\uc7ac \ub300\ud53c \ud6c8\ub828\uc744 \ud569\ub2c8\ub2e4.-0] PASSED
tests/test_core.py::test_classify[\uc0dd\ud65c \uc548\ub0b4-\ud6c8\ub828\uc774 \uc544\ub2d9\ub2c8\ub2e4. \uc2e4\uc81c \ud654\uc7ac\uc785\ub2c8\ub2e4.-3] PASSED
tests/test_core.py::test_classify[\uc0dd\ud65c \uc548\ub0b4-\uc9c0\uae08 101\ub3d9\uc5d0\uc11c \ud654\uc7ac\uac00 \ubc1c\uc0dd\ud588\uc2b5\ub2c8\ub2e4.-3] PASSED
tests/test_core.py::test_classify[\uc0dd\ud65c \uc548\ub0b4-\ud654\uc7ac \ubc1c\uc0dd \uc2dc \ud589\ub3d9\uc694\ub839 \uad50\uc721-0] PASSED
tests/test_core.py::test_classify[\uc2dc\uc124 \uc810\uac80-\uc18c\ubc29\uc2dc\uc124 \uc815\uae30\uc810\uac80-0] PASSED
tests/test_core.py::test_classify[\ud55c\ud30c \ub300\ube44-\ud55c\ud30c-2] PASSED
tests/test_core.py::test_classify[\ud3ed\uc5fc \uc548\ub0b4-\ud3ed\uc5fc-1] PASSED
tests/test_core.py::test_classify[\ubbf8\uc0c1-\uc548\ub0b4-1] PASSED
tests/test_core.py::test_classify[\ud654\uc7ac \ub300\ud53c \ud6c8\ub828-\ud654\uc7ac\uac00 \ubc1c\uc0dd\ud588\uc2b5\ub2c8\ub2e4\ub77c\ub294 \uac00\uc815\uc73c\ub85c \ud6c8\ub828\ud569\ub2c8\ub2e4.-0] PASSED
tests/test_core.py::test_classify[\uc0dd\ud65c \uc548\ub0b4-\uac00\uc2a4\uac00 \ub204\ucd9c\ub418\uace0 \uc788\uc2b5\ub2c8\ub2e4.-3] PASSED
tests/test_core.py::test_invalid_level[-1] PASSED
tests/test_core.py::test_invalid_level[4] PASSED
tests/test_core.py::test_invalid_level[True] PASSED
tests/test_core.py::test_invalid_level[2] PASSED
tests/test_core.py::test_invalid_level[None] PASSED
tests/test_core.py::test_invalid_level[1.5] PASSED
tests/test_core.py::test_upgrade_deadline PASSED
tests/test_core.py::test_target_and_null PASSED
tests/test_core.py::test_unknown_review PASSED
tests/test_core.py::test_ack_prevents_alert PASSED
tests/test_core.py::test_boundary_and_dedup PASSED
tests/test_core.py::test_non_target PASSED
tests/test_core.py::test_no_alert_other_levels[\uc0dd\ud65c \uc548\ub0b4] PASSED
tests/test_core.py::test_no_alert_other_levels[\ud3ed\uc5fc \uc548\ub0b4] PASSED
tests/test_core.py::test_no_alert_other_levels[\uc2e4\uc81c \ud654\uc7ac] PASSED
tests/test_core.py::test_concurrent_broadcasts PASSED
tests/test_core.py::test_concurrent_alerts PASSED
tests/test_core.py::test_concurrent_acks PASSED
tests/test_core.py::test_reset PASSED
tests/test_core.py::test_corrupt_json PASSED
tests/test_core.py::test_invalid_advance[-1] PASSED
tests/test_core.py::test_invalid_advance[1.2] PASSED
tests/test_core.py::test_invalid_advance[True] PASSED
tests/test_core.py::test_invalid_advance[1] PASSED
tests/test_core.py::test_clock_concurrent PASSED
tests/test_core.py::test_invalid_broadcast[patch0] PASSED
tests/test_core.py::test_invalid_broadcast[patch1] PASSED
tests/test_core.py::test_invalid_broadcast[patch2] PASSED
tests/test_core.py::test_invalid_broadcast[patch3] PASSED
tests/test_core.py::test_invalid_broadcast[patch4] PASSED
tests/test_safety_regressions.py::test_review_regressions[household-fire] PASSED
tests/test_safety_regressions.py::test_review_regressions[drill-denial-without-particle] PASSED
tests/test_safety_regressions.py::test_review_regressions[actual-fire-negated] PASSED
tests/test_safety_regressions.py::test_scoped_context[drill-denial-with-particle] PASSED
tests/test_safety_regressions.py::test_scoped_context[drill-denial-no-particle] PASSED
tests/test_safety_regressions.py::test_scoped_context[negated-topic] PASSED
tests/test_safety_regressions.py::test_scoped_context[negated-no-particle] PASSED
tests/test_safety_regressions.py::test_scoped_context[negated-contrast] PASSED
tests/test_safety_regressions.py::test_scoped_context[negated-situation] PASSED
tests/test_safety_regressions.py::test_scoped_context[denial-before-fire] PASSED
tests/test_safety_regressions.py::test_scoped_context[denial-after-fire] PASSED
tests/test_safety_regressions.py::test_scoped_context[denial-same-sentence] PASSED
tests/test_safety_regressions.py::test_scoped_context[hypothesis-and-independent-fire] PASSED
tests/test_safety_regressions.py::test_scoped_context[hypothesis-and-actual] PASSED
tests/test_safety_regressions.py::test_scoped_context[hypothetical-quote] PASSED
tests/test_safety_regressions.py::test_scoped_context[fire-during-education] PASSED
tests/test_safety_regressions.py::test_scoped_context[drill-and-independent-fire] PASSED
tests/test_safety_regressions.py::test_administrator_emergency_cannot_be_downgraded PASSED

============================= 76 passed in 37.44s ==============================
```

## Phase 3·4 최종 검증 — 2026-12-05 KST

이 절이 현재 코드의 최신 결과입니다. 위 Phase 1·2 실행 기록은 과거 기록으로 보존합니다.

### 실제 실행 명령

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/test_safety_regressions.py -k phase3 -v
AI_ENABLED=0 .venv/bin/python -m pytest -m "not llm and not integration" -v
AI_ENABLED=0 .venv/bin/python -m pytest -m integration -v -s
AI_ENABLED=0 .venv/bin/python -m pytest tests/test_ai_browser.py -v -s
AI_ENABLED=0 .venv/bin/python -m pytest -v -s
.venv/bin/python -m pip check
```

최종 전체 출력: **116 passed, 5 skipped, 1 warning in 42.65s** (`phase34-test-output.txt`).

- 총 수집: **121개**.
- 통과: **116개** (기본·mock 110개 + 실제 Chromium 브라우저 6개).
- 실패: **0개**.
- 미검증: **5개** (`pytest.mark.llm`, 실제 Ollama/Colab 없음으로 skip).
- 기존 테스트 76개는 유지. 그중 `test_no_fake_ai` 1개만 사용자 보완 지시 12.1에 따라 Phase 3 실제 코드 경로의 mock 검증으로 전환. 나머지 기존 테스트를 삭제·완화하지 않음.
- 의존성 설치 성공, `pip check`: No broken requirements found.
- LangGraph 하위 라이브러리의 `allowed_objects` 향후 기본값 변경 경고 1종. 실행 실패는 아니며 경고를 숨기지 않음.

### 검증 구분

| 범위 | 상태 | 내용 |
|---|---|---|
| 기존 방송/동 판정/확인/모의 알림/JSON 동시 접근 | PASS | 기존 핵심 및 브라우저 테스트 유지 |
| 추가 긴급 문장 3개 | PASS | 수정 전 3 failed, 수정 후 모두 3등급. `phase3-safety-before.txt` 보존 |
| Ollama 요청 형식·도구 실행·fallback·안전장치 | PASS (mock) | 실제 서버/모델이 아닌 고정 응답·예외 주입 |
| ContextVar 사용자 분리 | PASS (mock/단위) | 두 사용자 동시 도구 조회 분리 |
| 검증 문서 선택·캐시·cosine·임계값·임베딩 오류 | PASS (mock) | fixture 문서 및 mock 임베딩. 실제 공식 자료·bge-m3 아님 |
| 실제 LangGraph 노드/분기/결과 저장 | PASS (mock 모델) | LangGraph compile/invoke는 실제, 모델 응답만 mock |
| 초기화 중 모델 지연·삭제 ID 결과 차단 | PASS (mock) | 공유 잠금 획득 및 새 방송 보존도 검증 |
| 예열 1회·300초 설정·일반 타임아웃·오류 상태 | PASS (mock) | 실제 300초 대기 측정은 아님 |
| 지연된 AI와 카드 등록/Timer 공존 | PASS (Chromium + mock) | 질문·답변·로그를 Timer가 지우지 않음 |
| 화재 상황/대피 여부별 분기 | PASS (fixture) | 검증된 fixture 하위 항목만 사용. 실제 행동요령은 미확보 |
| 고정 SYSTEM_PROMPT/docstring | PASS | 첨부 지시의 문자와 비교 |
| Colab 노트북 | 문법 검증만 PASS | 9개 코드 셀 JSON/compile 확인. Colab 실행은 미검증 |

### 실제 모델 테스트 5개 — 모두 NOT TESTED

- T01 일부: 실제 요약과 방송 도구 질의응답.
- T05: 실제 검증 자료를 이용한 bge-m3 검색·출처. 공식 자료를 입력하지 않으면 Colab에서도 skip.
- T12: 실제 모델 요청과 공식 자료 부재의 추측 방지.
- T13: 실제 클라이언트 연결 오류 및 기본 서비스 보존.
- T17 일부: Colab GPU 확인과 실제 도구 선택 12문항. 전체 사용자 시연은 노트북 실행 후 별도 확인 필요.

Colab에서 `RUN_LLM_TESTS=1 AI_ENABLED=1 python -m pytest -m llm -v -rs`로 실행합니다. 실제 모델 테스트를 이 환경에서 통과했다고 주장하지 않습니다. 기본 테스트는 AI_ENABLED=0을 상속하여 실제 AI 백그라운드 실행과 네트워크 요청이 시연 검증을 바꾸지 않게 했습니다.

### 모델 실험의 출처

사용자 제공 Colab 측정: 개선 전 5/8 → 개선 후 기존 8/8·신규 4/4, **도구 선택 기준**. 첫 호출 181.3초는 측정값, 모델 로딩 때문이라는 설명은 추정. 이번 작업에서 재측정하지 않았으며 답변 정확도/전체 모델 성능 100%를 의미하지 않습니다.

### 남은 검증

공식 원문·출처 검증, 실제 모델/임베딩/Colab GPU 통합, RAG_MIN_SCORE=0.45의 실질의 보정, --share 공개 링크의 Colab 실실행. 코드 구현 완료와 전체 실제 통합 검증 완료는 다릅니다.

실제 모델 선택 실행도 `.venv/bin/python -m pytest -m llm -v -rs`로 확인했습니다: `5 skipped, 116 deselected, 1 warning in 2.08s`. 실제 모델을 호출하지 않은 상태임을 각 테스트의 skip 사유로 표시합니다. T05는 Colab에서 실제 폭염 질문 → search_guide → 공식 출처까지 검증하도록 작성했습니다.

## 2026-12-05 KST — main da5e87e 브라우저 E2E

기존 일반 123/123, 통합 6/6, 장면 스크립트 20/20 통과.
추가 테스트 포함 최종 일반 123 통과, 통합 12 통과·2 실패. 실제 LLM 테스트 5개는 범위 제외로 미실행.
실패는 열린 드롭다운의 새 항목 누락 및 화재 일부 상황의 대피 가능 여부별 동일 문구이다.
앱 코드는 변경하지 않았으며 실패를 xfail/skip 처리하거나 기존 테스트를 완화하지 않았다.
[9항목 결과·실측값·스크린샷·로그·미수정 이유](browser_e2e_report.md).
