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
