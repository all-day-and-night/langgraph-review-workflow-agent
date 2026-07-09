# 광고 컴플라이언스 LangGraph Review Workflow Agent

정책/가이드 RAG 기반으로 광고 소재 **검토 초안**을 생성하고, **Human-in-the-loop**로 승인·수정·반려를 기록하는 내부 검토 지원 시스템입니다.



### 에이전트 설명

- **역할**: 금융 광고 소재에 대해 정책·반려 사례를 검색(RAG)하고, LLM이 **검토 초안**(위험도, 인용, 수정 제안 등)을 작성합니다. **최종 승인·수정·반려는 사람**이 HITL UI에서 결정합니다.
- **워크플로우(요약)**: 사용자 질의 → 도구(`load_creative`, `search_policy_docs`, `search_rejection_cases` 등) → 필요 시 `submit_review_draft`로 초안 제출 → **1단** 승인/수정/반려 선택 → **2단** 상세 폼 → DB 저장 및(반려 시) 반려 사례 임베딩.
- **설계 방식**: **LangGraph**로 상태(`messages`, `pending_draft` 등)와 체크포인트를 스레드(`thread_id`)별로 유지하고, `create_agent`로 ReAct 루프를 구성합니다. 초안이 나오면 그래프가 **interrupt**로 멈추고, Streamlit이 `resume_payload`로 재개합니다.


### 동작 방식

- API `POST /api/v1/chat/stream`이 SSE로 토큰·`hitl`·`decision_saved` 이벤트를 보냅니다.
- 정책·반려 검색은 PostgreSQL **pgvector** 위 임베딩 유사도 검색입니다. **정책 문서는 `make ingest`(또는 `scripts/ingest_policies.py`)로 인덱싱**해야 `search_policy_docs`에 결과가 쌓입니다.
- 반려 결정이 저장되면 서비스 레이어에서 반려 사례 텍스트가 임베딩되어 이후 `search_rejection_cases`에 반영됩니다.




```mermaid
flowchart LR
  reset[reset_node]
  agent[agent]
  h1[hitl_action_choice]
  h2[hitl_detail_form]
  save[save_node]
  done[END]
  reset --> agent
  agent -->|pending_draft| h1
  agent -->|else| done
  h1 --> h2
  h2 --> save
  save --> done
```



## 사전 요구 사항

- Python 3.12+, Poetry, Docker(PostgreSQL)
- OpenAI API 키 (`OPENAI_API_KEY`)




## 사용자 가이드

### 환경 세팅 (Makefile 기준, 단계별)

아래는 **로컬 개발** 기준입니다. 

**`테스트 시나리오에서 ingest 전·후 테스트 요청 드립니다. `**

- **`make ingest` 전**: `policy_chunks`가 비어 있거나 매우 적어 `search_policy_docs` 결과가 없거나 빈약합니다. 에이전트는 근거 부족·정책 보강이 필요하다고 판단할 수 있고, **정책 관리(인덱싱) 페이지로 이동**하라는 안내(또는 링크)가 나올 수 있습니다.

- **`make ingest` 후**: 정책이 인덱싱되어 검토 초안의 **citation·근거**가 채워지기 쉽습니다. 시연·검증 시 **「마이그레이트만 한 뒤 질의」**와 **「seed + ingest 후 질의」**를 나란히 비교하면 차이를 명확히 볼 수 있습니다.

**` Makefile 참고해주세요. `** 

| 단계 | 명령 | 설명 |
|------|------|------|
| 1 | `make db-up` | PostgreSQL 등 Docker 기동 |
| 2 | `.env` 준비 | `cp .env.example .env` 후 `DATABASE_URL`, `OPENAI_API_KEY` 설정 |
| 3 | `poetry install` | Python 의존성 설치 |
| 4 | `make migrate` | Alembic으로 스키마 반영 |
| 5 | `make seed` | `poetry run python scripts/seed_data.py` — 크리에이티브 등 시드 데이터 |
| 6 | **`make ingest`** | `scripts/ingest_policies.py` — 정책 Markdown chunk + 임베딩을 DB에 적재 (**RAG 정책 검색 전 필수**) |
| 7 | `make api` | FastAPI (터미널 하나) |
| 8 | `make ui` | Streamlit (다른 터미널, `http://localhost:8501` 기본) |





### 권장 데모 시나리오


1. **DB 마이그레이트만 한 뒤 질의 (ingest 전)**  
   `make migrate`까지 수행하고 **`make ingest`는 아직 하지 않은 상태**에서 검토 채팅에 소재 검토를 요청합니다. (`load_creative`에 쓸 소재가 없으면 `make seed`만 먼저 해도 되고, **정책 인덱싱은 생략**해 두는 것이 이 시나리오의 포인트입니다.) 정책 검색이 비어 근거가 부족하면 에이전트가 **정책 인덱싱(정책 관리 페이지)** 으로 안내할 수 있습니다. 사이드바 또는 `http://localhost:8501/policy_manage` 로 이동해 정책을 추가·인덱싱합니다.

2. **채팅 예시 발화로 검토 → 수정·승인·반려**  
   검토 채팅 페이지의 **예시 발화**(또는 `AD-0001` 등 시드 소재 ID)를 붙여 넣어 검토를 요청합니다. 초안 스트리밍 후 **1단**에서 승인 / 수정 반영 / 반려 중 선택하고, **2단** 폼을 제출합니다. 수정·반려는 각각 폼에 맞게 입력합니다.

3. **반려 후 동일·유사 질의**  
   한 번 **반려**로 저장된 사례는 DB에 기록되고, 반려 상세 기반 **임베딩이 적재**되어 이후 검토에서 `search_rejection_cases` 유사 검색에 **참고**될 수 있습니다. (정책 쪽은 `make ingest`로 보강한 뒤와 비교해 보는 것이 좋습니다.)

4. **인덱싱·정책 추가 페이지**  
   **정책 관리** (`app/ui/pages/2_policy_manage.py`): MD 업로드·텍스트 입력으로 정책을 추가하고 인덱싱합니다. `make ingest`는 저장소에 있는 정책 소스를 일괄 인덱싱할 때 사용합니다.

5. **승인·수정·반려 이력 확인**  
   **검토 이력** (`app/ui/pages/3_review_history.py`): 결정 유형·기간 필터로 목록 조회.  
   **반려 임베딩** (`app/ui/pages/4_rejected_embeddings.py`): 반려로 적재된 사례 목록·유사도 검색.



### Chat 동작

- 체크포인터(PostgreSQL)가 스레드별 상태를 보관합니다.
- 서버는 `aget_state`로 **인터럽트 대기 여부**를 판별한 뒤, 대기 중이면 `Command(resume=...)`로 재개합니다.
- **에이전트 질의/답변 로그**: API 프로세스 표준 로그에 `app.agent.chat` 로거로 남습니다. 사용자 메시지·`resume_payload` 요약·스트리밍으로 모은 어시스턴트 텍스트(길면 잘림)·HITL 인터럽트 시점 등. 레벨은 환경 변수 `LOG_LEVEL`(기본 `INFO`)과 `create_app`에서 `app.agent`·`app.api`·`app.services`에 적용됩니다.


## Streamlit 페이지

- **검토 채팅** (`app/ui/pages/1_review_chat.py`): 소재 검토 요청 → 초안 스트리밍 → 1단 버튼 선택 → 2단 상세 폼 → 저장 결과
- **정책 관리** (`app/ui/pages/2_policy_manage.py`): 정책 목록, MD 업로드/텍스트 입력으로 지식 보강·인덱싱
- **검토 이력** (`app/ui/pages/3_review_history.py`): 승인·수정·반려 결정 목록·상세
- **반려 임베딩** (`app/ui/pages/4_rejected_embeddings.py`): 반려 사례 목록·유사도 검색

근거 부족(`evidence_sufficiency: insufficient`) 또는 ingest 전 정책 부재 시 검토 화면에서 정책 관리 페이지로 안내할 수 있습니다.



## 검증 (과제 README 권장)

1. **데모(예상 질문 2~3개)**  
   - Streamlit 검토 채팅에서 예시 발화(예: `AD-0001` …)를 붙여 넣어 요청합니다.  
   - 초안이 끝나면 1단에서 승인/수정/반려를 고르고, 2단 폼을 제출합니다.  
   - 성공 시 상단에 “결정이 반영되었습니다”가 뜨고, API `GET /api/v1/metrics/summary`로 호출 수가 늘었는지 확인합니다.

2. **지표 3종** (`GET /api/v1/metrics/summary`)  
   - **지연**: 평균 또는 p95 등 응답에 포함된 지연 지표  
   - **근거 포함률**: citation이 포함된 검토 비율  
   - **의사결정 비율**: `approve` / `edit` / `reject` 비중  

3. **의사결정 기록**  
   - SSE `decision_saved` 이벤트의 `review_id`, 또는 DB `review_decisions`·`rejection_cases`에서 동일 스레드/소재와 연결된 행 확인  



## 문제 해결 전략 (요약)

- **인덱싱**: Markdown을 `##` 기준 chunk, `text-embedding-3-small` 임베딩
- **검색**: 소재 텍스트로 정책 chunk + 반려 사례 유사도 검색
- **근거 부족**: citation score 임계값 미달 시 `insufficient` 표시, 정책 추가 후 재검토
- **Human-in-the-loop**: LangGraph `interrupt` 두 번(선택 → 상세) → `persist_human_review_result`로 저장

