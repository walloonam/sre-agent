너는 SRE/플랫폼 엔지니어링 전문가이자 Python 백엔드 아키텍트다.
Prometheus Alertmanager, Prometheus HTTP API, Loki HTTP API와 연동되는
"AI SRE Agent"의 실행 가능한 스켈레톤 코드를 생성해줘.

핵심 설계 원칙:
- LangGraph를 사용해 고정된 상태 머신으로 흐름을 구현한다.
- AutoGPT 스타일이나 반복적인 LLM 호출은 사용하지 않는다.
- 기본 분석은 Rule 기반 Python 코드로 수행한다.
- LLM은 Google Gemini만 사용하며, 호출은 최소화(기본 0회, 필요 시 1회).
- RAG는 이번 버전에서는 구현하지 않지만, 나중에 쉽게 추가할 수 있도록 확장 포인트를 남긴다.
- 장애 처리 결과는 계속 히스토리로 누적 저장된다.

전체 목표:
1) Alertmanager Webhook으로 Alert 수신
2) Prometheus / Loki로 근거 수집
3) Rule 기반 원인 분석
4) (조건부) Gemini 1회로 최종 요약/권장 조치 생성
5) 결과 리포트 저장(히스토리 누적)
6) Slack 알림 전송(선택)
7) (선택) DRY-RUN remediation (allowlist 기반)

기술 스택:
- Python 3.11+
- FastAPI + Uvicorn
- LangGraph
- httpx
- pydantic-settings (.env)
- google-genai SDK (Gemini 전용, OpenAI 코드 금지)
- pytest
- Dockerfile + docker-compose.yml

LLM(Gemini) 사용 규칙:
- ENABLE_GEMINI=false가 기본
- 애매하거나 복합적인 장애에서만 1회 호출
- Gemini는 이미 수집된 사실(metrics/logs/rules)만 입력으로 사용
- 모델/키는 env로 설정(GEMINI_API_KEY, GEMINI_MODEL)

LangGraph 상태 머신 요구:
- State(TypedDict):
  - alert_raw
  - incident (normalized)
  - context (labels 기반)
  - metrics_summary
  - logs_excerpt
  - rule_analysis_result
  - final_report
  - final_report_text (검색용 단일 텍스트 필드, 항상 생성)
  - flags: need_llm, dry_run, enable_remediation

- Graph nodes:
  1) normalize_alert
  2) rule_analyze
  3) collect_metrics (Prometheus)
  4) collect_logs (Loki)
  5) decide_llm
  6) gemini_summarize (옵션)
  7) build_report (LLM 없이도 리포트 생성 가능)
  8) persist_history
  9) notify_slack (선택)
 10) remediate (기본 DRY-RUN)

- gemini_summarize는 조건부 분기로만 실행

API 엔드포인트:
- POST /webhook/alertmanager
- GET /incidents
- GET /incidents/{id}
- GET /healthz
- GET /readyz

Prometheus/Loki 연동:
- Prometheus:
  - /api/v1/query
  - /api/v1/query_range
- Loki:
  - /loki/api/v1/query_range
- 모든 호출은 httpx로 타임아웃/리트라이 포함

Rule 기반 분석 요구:
- alertname/labels/annotations 기반으로 원인 가설 생성
- 최소 포함 룰:
  - OOMKilled
  - KubePodCrashLooping
  - HighErrorRate
  - HighLatency
  - NodeDiskPressure
- 각 룰은 "가능 원인", "확인 쿼리", "즉시 조치(드라이런)"를 반환

히스토리 저장 요구(중요):
- 장애 결과를 표준 Incident 모델로 저장
- 기본 저장소는 FileStore (JSON 파일)
- 저장 위치: ./data/incidents/
- 저장 시 항상 final_report_text 필드를 채운다
- Store 인터페이스로 분리하여 나중에 DB/벡터/RAG 확장 가능하게 한다

Remediation 요구:
- 기본은 DRY-RUN
- allowlist 기반 액션만 지원
  - 예: rollout restart deployment, scale
- 실제 적용은 ENABLE_REMEDIATION=true일 때만

프로젝트 구조(이대로 생성):
- app/
  - main.py
  - api/routes.py
  - core/config.py
  - core/logging.py
  - graph/workflow.py
  - models/alertmanager.py
  - models/incident.py
  - clients/prometheus.py
  - clients/loki.py
  - analyzers/rule_based.py
  - analyzers/gemini.py
  - store/store_base.py
  - store/file_store.py
  - notifications/slack.py
  - remediators/k8s_stub.py
  - utils/time.py
  - utils/ids.py
- data/incidents/ (샘플 1개 포함)
- tests/ (기본 테스트 2~3개)
- Dockerfile
- docker-compose.yml
- .env.example
- README.md

README 요구:
- 환경변수 설명(PROM_URL, LOKI_URL, ENABLE_GEMINI, GEMINI_API_KEY, DRY_RUN 등)
- 로컬 실행/도커 실행 방법
- Alertmanager webhook curl 예시
- 히스토리 파일 포맷 설명
- DRY-RUN remediation 정책 설명
- 향후 RAG 확장 포인트 설명

추가 제약:
- OpenAI 관련 코드는 절대 포함하지 말 것.
- 코드가 바로 실행 가능한 수준이어야 한다.
- 타입 힌트와 docstring을 포함한다.
- TODO는 최소화한다.
