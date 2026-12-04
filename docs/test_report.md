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
