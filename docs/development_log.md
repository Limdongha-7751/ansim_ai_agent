# 실제 개발 기록

개발 범위: 임동하 1인 프로젝트, Phase 1·2만 구현. 코드 작성과 검증은 Codex가 수행.

## 2026-12-05 KST — Phase 1
- 첨부 전체 명세와 우선 범위 변경 지시 확인.
- GitHub clone 시 `fatal: could not read Username for 'https://github': No such device or address` 발생.
  원격 내용을 확인하지 못했으므로 별도 로컬 Git 저장소에 작업. 기존 원격 코드와 병합·push는 하지 않음.
- config, clock, safety, storage, notification 및 가상 사용자 구현.
- 공유 RLock과 같은 디렉터리 임시 파일/os.replace로 단일 프로세스 동시 접근 보호.
- 위험도 상향만 허용, 확인 기한 보존, 3등급 확인 대기 해제.
- 의존성 설치가 진행 중인 상태에서 첫 pytest 실행은 `No module named pytest`로 실행되지 않음.
  설치 완료 후 다시 실행하여 실제 결과를 별도 기록.
- 설치 완료 후 핵심 테스트: 41 passed in 0.56s. 코드 테스트 실패 없음.
- Phase 1 완료 후 지정된 메시지로 로컬 커밋 생성.

## Phase 2
- Gradio 3역할 화면, 1초 Timer, 대상 동 표시, 확인/시간 이동/초기화, 긴급 화면 구현.
- agent/rag/tools/graph는 후속 함수 규격만 작성. 실제 AI 실행·백그라운드 작업 없음.
- 공식 자료 미확보 상태로 입력 템플릿과 화면 미검증 표시 작성.
- 첫 Gradio 실행 실패: 최신 FastAPI telemetry와 opentelemetry API 불일치로 startup-events HTTP 500.
  FastAPI 0.115.14 고정 후 서버 정상 실행. 원본 오류는 initial-server-error.txt 보존.
- 최초 화면 콜백 포함 52개 테스트 통과. 같은 시각 등록 시 최신 방송 우선 정렬 보완 후 53개 통과.
- Chromium 최초 자동화 실패: Gradio dropdown 역할을 combobox로 지정했으나 실제는 listbox.
  실패 1건 후 불필요한 대기를 중단하고 선택자를 수정. 원본 initial-browser-test-output.txt 보존.
- 두 번째 브라우저 실행 실패 1건: 기본 단수 예시가 이미 선택되어 change 이벤트가 발생하지 않음.
  value=None 및 select 이벤트로 수정하여 같은 예시 재선택도 지원. second-browser-test-output.txt 보존.
- 외부 Google Font 인증 오류 관찰. 로컬 시스템 폰트로 변경하여 외부 폰트 의존 제거.
- 테스트 실패를 삭제하지 않았으며 같은 테스트를 수정된 앱에 재실행.
- 수정 후 브라우저 5 passed in 37.33s. 별도 세션 자동 갱신 0.327초 실측.
- 확인 완료 0건, 미확인 29분 0건·30분 1건, 재조회 중복 방지, 전체 대상, 화재 화면을 브라우저에서 검증.
- emergency-ui.png를 열어 긴급 방송과 미검증 문구를 직접 확인.
- pip check: No broken requirements found.
- 최종 전체 실행 `python -m pytest -v -s`: 58 passed in 34.34s, 실패 0. 최종 자동 갱신 실측 0.333초.
- Phase 2 검증 후 지정된 메시지로 두 번째 로컬 커밋 생성. 원격 push 미수행.

## 2026-12-05 KST — 외부 리뷰 위험도 판정 수정
- 기준: PR #1, 6b9cbf5. PR이 열린 상태임을 확인하여 기존 feat/phase1-phase2-integration 브랜치에서 수정.
- 구현 변경 전에 tests/test_safety_regressions.py에 제보 3건을 추가하고 실행: 3 failed in 0.04s. 실제 결과 0/0/3으로 재현.
- 원인: 본문 전체의 단어 가정/훈련에 의한 과도한 억제, 조사 생략 미처리, 실제 화재 구절의 부정 미처리.
- safety.py: 인용·가정/예방교육 구절만 마스킹하고, 실제 화재/상황의 직접 부정만 마스킹. 문장 경계를 넘는 발생 신호 결합 방지. 훈련이 아닙니다/훈련 아닙니다 모두 처리.
- 부정 또는 가정 뒤/앞/동일 문장의 독립적인 화재 신호는 보존. 관리자 지정 3등급과 finalize_level의 하향 금지 정책은 유지.
- 제보 3건 수정 후 3/3/0. 문맥·부정 범위·관리자 등급에 대한 추가 검증 포함 신규 테스트 18개.
- 변경 파일은 safety.py, tests/test_safety_regressions.py, docs/development_log.md, docs/test_report.md로 제한. 다른 모듈과 기존 테스트 수정 없음.
- 최종 전체 실행: 76 passed in 37.44s. 기존 58개 + 신규 18개, 실패 0/미검증 0. 브라우저 5개 포함; 자동 갱신 0.830초. 수정 전 실패와 수정 후 전체 출력을 test_report.md에 보존.
- Phase 3 미착수. 기존 PR 브랜치에 지정 메시지의 후속 커밋을 추가하며 강제 push 없이 반영.

## 2026-12-05 KST — Phase 3·4 구현
- 최신 첨부(보완 지시 12절 포함)를 적용. main의 Phase 1·2 병합 커밋 9481d55에서 feat/phase3-ai 생성.
- 사용자 확정 SYSTEM_PROMPT와 두 도구 docstring을 문자 그대로 적용하고 비교 검증. 모델 qwen2.5:7b, temperature=0, keep_alive=-1, 임베딩 bge-m3 고정.
- ai_runtime.py: 300초 백그라운드 예열 1회와 상태, 일반 요청 15초 timeout. 예열 실패 시 핵심 기능 유지.
- agent/tools: 실제 Ollama 도구 정의·실행·tool 메시지·답변, 허용 목록/인자/주제 검증, fallback 로그, 복구 미정/자료 부재 고정 문구, 공식 검색 원문만 안전 답변으로 제공. calculate_time 제거.
- rag: verified 문단만 임베딩, 해시 캐시, NumPy cosine, 미확보/실패 상태와 빈 결과. 템플릿은 YAML front matter로 변환하되 본문·URL을 비움.
- graph: 실제 LangGraph 노드/조건 분기, 별도 스레드, 모델 호출 중 저장소 잠금 없음, 최종 ID 존재 검사로 초기화 이후 결과 유입 차단.
- app: 질문/로그/출처, 예열 상태, 카드 요약/자료/경로, 상황·대피 가능 여부별 화재 분기, --share 기본 False. 기존 refresh 반환 계약을 유지해 기존 검증을 보존.
- 명시 허용된 tests/test_app.py::test_no_fake_ai만 미구현 검증에서 실제 도구 경로의 mock 검증으로 전환. 이 테스트의 calculate_time 미구현 호출도 제거. 나머지 기존 테스트를 삭제·완화하지 않음.
- tests/conftest.py에서 기본/브라우저 실행은 AI_ENABLED=0으로 격리. 신규 AI 테스트는 mock 응답만 사용. 실모델 테스트는 RUN_LLM_TESTS=1 명시 실행 시만 활성화.
- 추가 긴급 누락 3문장을 구현 수정 전 실행하여 3 failed를 재현. 명사형 화재 발생/확인된 가스 누출/화재가 났어요 패턴을 보완하여 기존 오탐 방지와 함께 통과.
- 신규 tests/test_ai.py, test_rag.py, test_check_ollama.py: 도구 보완, 사용자 컨텍스트, 복구/출처 보장, 캐시/검색 오류, 그래프 분기/JSON/초기화 경쟁, 비동기 등록, 예열 상태를 검증.
- 기존 브라우저 5개 통과. 신규 mock AI 브라우저 테스트 1개 통과: 질문 대기 중 다른 세션 방송 등록/Timer 갱신 및 질문·답변·로그 보존.
- scripts/check_ollama.py는 확정 프롬프트/함수 정의로 12문항의 원래 도구 선택만 집계. 보완을 모델 성공으로 세지 않음.
- Colab 노트북 9개 코드 셀을 생성하고 JSON/셀 문법 검증. Colab 및 실제 모델 실행은 하지 않았음.
- requirements 설치 성공, pip check: No broken requirements found. LangGraph 의존 라이브러리에서 향후 기본 설정 변경 경고 1종 관찰; 현재 테스트 실패는 아님.
- 최종 전체 실행: 116 passed, 5 skipped, 1 warning in 42.65s. 실제 모델 5개는 실행하지 않음. 전체 출력과 수정 전 긴급 누락 3건 실패 출력을 docs에 보존.
- SYSTEM_PROMPT와 docstring은 첨부 문자열과 일치. 기존 test_core.py/test_browser.py는 원문 그대로 유지함을 비교 확인.
- 노트북 9개 코드 셀은 문법 검증만 완료. 공식 자료·모델·Colab 실통합은 후속 사용자 검증이 필요.

## 2026-12-05 KST — 브라우저 E2E 검증

- main `da5e87e` 기준 `test/browser-e2e`에서 기존 테스트를 재실행하고 두 Chromium 창으로 직접 점검.
- 앱/의존성/안전자료 변경 없음. 추가 브라우저 테스트 8개와 스크린샷·측정값·원본 로그 보존.
- 열린 목록의 새 항목 누락 재현. 동일 선택값 생략만으로 해결되지 않아 해당 임시 변경은 되돌림.
- 화재 12조합 중 일부 동일 원문은 임의 수정하지 않음. 두 실패 테스트를 유지.
- 추가 테스트의 중첩 `.prose` 선택자 오류를 Markdown 컨테이너 선택자로 수정하고 전체 통합 테스트 재실행.
- 최종 pytest: 135 통과 / 2 실패 / 실제 LLM 5개 미실행. [상세 결과](browser_e2e_report.md).
