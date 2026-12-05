# Phase 3·4 실제 구현 구조

```mermaid
flowchart TD
    A[방송 구조화 입력·원고] --> B[규칙 위험도 / JSON 동기 저장]
    B --> C[기본 카드 즉시 표시]
    B --> D[백그라운드 run_graph]
    D --> E[classify]
    E -->|3등급| F[emergency: 상황별 검증 자료만]
    E -->|0~2등급| G[summarize: Ollama JSON]
    G --> H[recheck: finalize_level 상향만]
    H -->|3| F
    H -->|1 또는 2| I[rag: 검증 문단 벡터 검색]
    H -->|0| J[output]
    I --> J
    F --> J
    J --> K[transaction: 해당 ID 존재 확인 후 반영]
```

LangGraph StateGraph를 실제 compile/invoke하며 graph_path에 방문 노드를 기록합니다. LLM·임베딩 연산 동안 저장소 잠금을 보유하지 않습니다. 기본 저장이 완료된 뒤 스레드를 시작하고, 초기화로 ID가 없어졌다면 결과를 저장하지 않습니다. 기존 등급과 확인 기한을 다시 읽어 상향만 반영합니다.

```mermaid
flowchart TD
    Q[질문 + 사용자별 ContextVar] --> S[고정 SYSTEM_PROMPT + 두 도구 / Ollama]
    S --> V[허용 이름·인자·질문 주제 검증]
    V -->|유효| L[route=llm]
    V -->|미선택·잘못된 호출| R[route=fallback 규칙 보완]
    L --> T[읽기 전용 도구 실행 최대 2회]
    R --> T
    T --> M[tool 메시지 → 최종 모델 응답]
    M --> N[코드 안전장치: 복구 미정 / 근거 없는 안내 차단 / 출처 제한]
    N --> O[답변·출처·처리시간·실행 로그]
```

안전 검색 답변은 검색된 원문만 제공하며 생성 모델의 추가 행동요령은 버립니다. 오류는 route=error/status=error로 처리합니다. 도구에는 사용자 ID, 확인 또는 알림 변경 함수를 노출하지 않습니다.

RAG는 YAML front matter의 verified=true·출처·제목·기관·본문이 있는 문서만 선택합니다. 문단 배열을 bge-m3로 임베딩하고 정규화한 NumPy 벡터와 질의 벡터의 내적을 계산합니다. 내용 해시 기준 메모리 캐시를 사용하며 임계값 0.45는 잠정값입니다. 미확보/임베딩 실패는 빈 결과와 상태 로그로 남기며 키워드 대체는 없습니다.

앱 예열은 단일 스레드 1회, 최대 300초이고 일반 요청 timeout은 15초입니다. Timer와 질문 이벤트를 분리하며 Timer 출력에는 질문·답변·로그가 포함되지 않습니다. 기존 확인/30분 모의 알림은 AI와 독립입니다.
