# AI SRE Agent (스켈레톤)

FastAPI 기반 AI SRE 에이전트로, Alertmanager 웹훅을 수신하고 Prometheus/Loki에서 근거를 모아 룰 기반 분석을 수행합니다. 필요 시 Gemini를 한 번만 호출해 요약/조치를 제안하고, 결과를 히스토리에 저장하며 Slack 알림과 드라이런(Remediation)을 지원합니다.

## 요구 사항
- Python 3.11+
- 의존성: `requirements.txt` 참고
- 선택: Docker + docker-compose

## 환경 변수 (`.env`)
- `PROM_URL` (기본: `http://localhost:9090`)
- `LOKI_URL` (기본: `http://localhost:3100`)
- `SLACK_WEBHOOK` (선택)
- `ENABLE_GEMINI` (기본 `false`)
- `GEMINI_API_KEY`, `GEMINI_MODEL` (Gemini 사용 시 필요)
- `DRY_RUN` (기본 `true`)
- `ENABLE_REMEDIATION` (기본 `false`, allowlist 기반)
- `HISTORY_DIR` (기본 `./data/incidents`)
- `REQUEST_TIMEOUT`, `REQUEST_RETRIES`

## 로컬 실행
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # 값 수정
uvicorn app.main:app --reload
```

## Docker 실행
```bash
docker-compose up --build
# 서비스: http://localhost:8000
```

## 프론트엔드 (Vite + React)
- 위치: `frontend/`
- 개발 서버:
```bash
cd frontend
npm install
npm run dev  # 기본 http://localhost:5173
```
- API 베이스 변경 시 `.env`에 `VITE_API_BASE=http://localhost:8000` 등 설정.
- 빌드 후 백엔드에서 서빙하려면 `npm run build` 후 `app/main.py`가 자동으로 `frontend/dist`를 정적 경로로 마운트합니다.

## API 엔드포인트
- `POST /webhook/alertmanager` — Alertmanager 페이로드 수신
- `GET /incidents` — 저장된 인시던트 목록
- `GET /incidents/{id}` — 인시던트 상세 조회
- `GET /healthz`, `GET /readyz`

### Alertmanager 웹훅 예시
```bash
curl -X POST http://localhost:8000/webhook/alertmanager \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{
  "receiver": "sre",
  "status": "firing",
  "alerts": [{
    "status": "firing",
    "labels": {"alertname": "KubePodCrashLooping", "pod": "demo-123", "severity": "critical"},
    "annotations": {"summary": "Pod demo-123 restarting repeatedly"}
  }]
}
EOF
```

## 히스토리 저장
- 기본 저장소: `./data/incidents/`의 JSON 파일
- 각 레코드는 `app/models/incident.py` 스키마를 따르며 검색용 `final_report_text`를 항상 채움
- 예시: `data/incidents/sample.json`

## DRY-RUN 리메디에이션
- allowlist: `rollout_restart`, `scale`
- `DRY_RUN`(기본 true), `ENABLE_REMEDIATION`(기본 false)로 제어
- 이 스켈레톤은 클러스터 호출 없이 로그에만 기록

## RAG 확장 포인트
- `FileIncidentStore`는 `IncidentStore` 인터페이스 구현체로, DB/벡터 스토어로 교체 가능
- `graph/workflow.py` 상태 머신은 향후 RAG 조회 노드 추가에 대비해 모듈식으로 구성
