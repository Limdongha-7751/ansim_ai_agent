# 안심이 (ANSIM AI) — Phase 3·4

6팀 · 임동하 1인 개발 · 청력이 저하된 어르신을 위한 생활방송 안내 시연.

**Phase 3·4 코드 구현 및 mock/브라우저 검증을 진행했습니다. 이 개발 환경에서는 실제 Ollama 모델·Colab GPU 통합을 실행하지 않았습니다. 공식 안전자료도 아직 미확보입니다.** 최신 실행 결과는 `docs/test_report.md`를 확인하세요. 테스트 mock 결과를 실제 모델의 성능으로 해석하지 마세요.

## 실행 방법

Python 3.10 이상. 새 환경:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

http://127.0.0.1:7860 접속. `--host`, `--port` 옵션 지원. 기본은 비공개 로컬 실행이고, Colab에서만 필요한 경우 `python app.py --share`로 공개 링크를 생성합니다.

모델이 없어도 방송 카드·위험도 판정·확인·모의 알림은 작동합니다. AI를 명시적으로 끄려면 `AI_ENABLED=0 python app.py`를 실행하세요. `.env.example`은 참고용이며 자동 로드하지 않습니다. 환경변수는 운영체제 또는 Colab 셀에서 설정합니다.

AI 실행 환경에는 별도 Ollama 설치와 다음 모델이 필요합니다.

```bash
ollama serve
# 다른 터미널에서
ollama pull qwen2.5:7b
ollama pull bge-m3
```

앱 시작 시 백그라운드 예열 1회(최대 300초)를 수행합니다. 예열 전에는 `AI 준비 중(모델 로딩)`과 비활성 질문 버튼, 실패하면 `AI 사용 불가 — 방송 카드·긴급 안내·보호자 알림은 정상 작동`을 표시합니다. 실패 후 서버 환경을 복구하고 앱을 재시작하세요. 일반 Ollama 요청의 기본 타임아웃은 15초입니다.

## 확정 모델 및 설정

- LLM `qwen2.5:7b`, `options={"temperature": 0}`, `keep_alive=-1` — 고정
- 임베딩 `bge-m3`, `ollama.Client.embed` — 고정
- `OLLAMA_HOST`: 기본 http://localhost:11434
- `LLM_TIMEOUT`: 일반 요청 기본 15초 (예열은 별도 300초)
- `AI_ENABLED`: 기본 1, 테스트·AI 없는 시연은 0
- `RAG_MIN_SCORE`: 기본 0.45, **실측 보정 전 잠정값**
- `DB_PATH`, `POLL_INTERVAL`(1초), `ACK_TIMEOUT_MINUTES`(30분)

사용자가 제공한 Colab 도구 선택 실험: 개선 전 5/8, 프롬프트 개선 후 기존 8/8·신규 4/4. 첫 호출 181.3초는 제공된 측정값이며 원인이 모델 로딩이라는 설명은 추정입니다. 답변 정확도 또는 모델 전체 성능이 100%라는 의미가 아닙니다. 본 작업에서 해당 수치를 재측정하지 않았습니다.

## 구현된 흐름

1. 관리사무소 입력 → 규칙 위험도 판정 → 원고/구조화 정보 JSON 저장 → 기본 카드 표시.
2. 저장 후 별도 스레드에서 실제 LangGraph 실행. 처리 중 `쉬운 안내 준비 중`, 실패 시 원문 확인 안내.
3. 최초 3등급은 LLM 예열/응답을 기다리지 않고 긴급 경로. 화재 상황과 대피 가능 여부의 해당 검증 자료만 표시.
4. 일반 방송은 요약 → 등급 재검증(상향만) → 1·2등급이면 벡터 RAG → 결과 저장. LLM/임베딩 호출 중에는 저장소 잠금을 잡지 않음.
5. 질문은 두 도구(get_broadcast/search_guide)를 실제 Ollama에 제공. 호출이 없거나 잘못된 도구/인자/명백한 주제 불일치라면 규칙 보완을 `route=fallback`으로 기록. 도구 실행 최대 2회.
6. 복구 시각 미정과 검색 실패 문구는 코드가 보장. 안전 질문 답변은 검색된 공식 문단만 제공하여 모델의 근거 없는 추가 행동요령을 제거. 출처는 도구 결과에서만 가져옴.
7. Timer는 질문·답변·로그를 갱신하지 않음. 사용자 컨텍스트는 ContextVar로 요청별 분리.
8. 초기화 후에는 삭제된 방송 ID의 AI 결과를 저장하지 않음. 확인/모의 알림 로직은 AI와 독립.

## 공식 자료 입력

현재 템플릿 본문과 URL은 비어 있습니다. 사용자가 공식 원문과 발행 기관·출처를 확인한 뒤에만 `verified: true`로 설정하세요.

```yaml
---
title: ""
publisher: ""
source_url: ""
verified: false
---
```

`data/guides/*.md` 본문을 빈 줄로 문단 구분합니다. 검증된 문서만 bge-m3로 임베딩하며, 내용 해시 기준 메모리 캐시와 NumPy 코사인 유사도를 사용합니다. 문서 변경 시 재계산하며 검색 실패 시 키워드 검색으로 대체하지 않습니다. 자료가 없으면 `검증된 공식 자료 없음`을 표시합니다.

`data/fire_guide.json`은 네 가지 화재 상황별 `escape_options`에 `가능`/`불가능`/`모름` 항목이 있습니다. 각 항목의 text/source_url/verified를 독립적으로 검토해야 합니다. 선택한 분기가 미검증이면 다른 분기의 안내를 대신 제공하지 않습니다. 가스 사고에 화재 안내를 재사용하지 않습니다.

## 테스트와 Colab 순서

```bash
python -m pytest -m "not llm and not integration" -v
# Chromium 브라우저 검증 (AI는 mock 또는 비활성화)
pip install -r requirements-dev.txt
CHROMIUM_PATH=/usr/bin/chromium python -m pytest -m integration -v -s
# 실제 모델이 준비된 Colab에서만
python scripts/check_ollama.py
RUN_LLM_TESTS=1 AI_ENABLED=1 python -m pytest -m llm -v -rs
```

`notebooks/ANSIM_AI_Colab.ipynb`의 9개 실행 셀: GPU 확인 → zstd/Ollama 설치·서버 준비 대기 → 모델 2개 다운로드 → Git/의존성 → 기본/mock 테스트 → 12문항 선택 실험 → 실제 모델 pytest → ollama ps → Gradio --share.

노트북은 `feat/phase3-ai`를 기본 사용하며 PR 병합 후 `main`으로 바꿀 수 있습니다. 공식 자료를 채우지 않으면 실제 RAG 테스트는 SKIPPED로 남습니다. `check_ollama.py`는 규칙 보완을 실행하지 않고 원래 모델 도구 선택의 정답·미선택·오선택·오류·평균/최대 시간을 출력합니다. 예열 시간은 별도로 측정합니다.

## 주요 파일

| 파일 | 역할 |
|---|---|
| config.py / clock.py / safety.py | 설정 / 시뮬레이션 시계 / 규칙 위험도 |
| storage.py / notification.py | 잠금·JSON 원자 저장 / 확인·모의 알림 |
| ai_runtime.py | 모델 클라이언트·한 번의 비동기 예열 |
| agent.py / tools.py | Function Calling·보완·안전장치 / 사용자별 읽기 전용 두 도구 |
| rag.py / graph.py | 검증 문서 벡터 검색 / 실제 LangGraph |
| app.py | 세 역할 화면·질문·Timer·분기별 화재 자료 |
| scripts/check_ollama.py | 실제 모델 도구 선택 12문항 평가 |
| notebooks/ANSIM_AI_Colab.ipynb | Colab 실행/검증 순서 |
| tests/ / docs/ | 기본·mock·브라우저·실모델 테스트 및 실제 개발 기록 |

## 한계

가상 사용자 전용이며 실제 문자·이메일·전화·긴급 신고는 발송하지 않습니다. 확인 버튼은 실제 읽기/이해를 보장하지 않습니다. 규칙 기반 재난 판정은 제한된 학습 시나리오이며 의료·재난·구조 판단을 대신하지 않습니다. AI는 틀릴 수 있고 공식 자료 미확보 상태에서는 행동요령을 제공하지 않습니다.

단일 프로세스 시연용입니다. 다중 worker·인증·실제 개인정보를 지원하지 않습니다. 시뮬레이션 시간은 버튼으로만 진행하고 서버 재시작 시 당일 08:00 KST로 돌아가므로 시연 전에 초기화하세요. 자료의 verified 표시는 운영자가 검증했다는 선언이며 프로그램이 기관의 진위를 자동 검증하는 기능은 아닙니다.

---

## 기존 저장소 소개 (원문 보존)

# ansim_ai_agent
# ANSIM AI (안심이)

청력이 저하된 독거노인을 위한 AI 생활방송 및 재난안전 안내 서비스

## 프로젝트 정보
- 남서울대학교 컴퓨터소프트웨어학과
- 기말 대체과제 6팀
- 개발자: 임동하 , 김시온

## 주요 기능
- 아파트 방송 자동 전달
- AI 기반 방송 요약 및 질의응답
- 위험도 분류 및 긴급 안전 안내
- 공식 재난안전 행동요령 검색
- 방송 확인 상태 관리
- 보호자 모의 알림

## 기술 스택
- Python
- RAG
- Function Calling
- LangGraph
- Ollama
- Gradio
- Google Colab GPU

## 개발 상태
현재 개발 진행 중이며, 구현 완료 후 실행 방법과 테스트 결과를 업데이트할 예정입니다.
