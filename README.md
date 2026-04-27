# 🤖 Agentic AI Business Automation System

Production-ready Agentic AI platform combining **LangChain**, **FastAPI**, **MLflow**,
**Prefect**, **FAISS**, **Redis**, and **PostgreSQL** into a fully monitored,
Dockerised system with CI/CD.

---

## 📋 Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Quick Start — Docker Compose](#2-quick-start--docker-compose)
3. [Local Development Setup](#3-local-development-setup)
4. [Running the Tests](#4-running-the-tests)
5. [API Usage Examples](#5-api-usage-examples)
6. [MLOps Pipeline](#6-mlops-pipeline)
7. [Monitoring & Dashboards](#7-monitoring--dashboards)
8. [Kubernetes Deployment](#8-kubernetes-deployment)
9. [CI/CD with GitHub Actions](#9-cicd-with-github-actions)
10. [Environment Variables Reference](#10-environment-variables-reference)
11. [Project Structure](#11-project-structure)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Prerequisites

| Tool | Min Version | Purpose |
|------|-------------|---------|
| Docker | 24.x | Container runtime |
| Docker Compose | 2.x | Multi-service orchestration |
| Python | 3.11+ | Local development |
| Git | 2.x | Source control + DVC |
| OpenAI API Key | — | LLM backend |

---

## 2. Quick Start — Docker Compose

```bash
# ── 1. Clone the repository ───────────────────────────────────
git clone https://github.com/your-org/agentic-ai-system.git
cd agentic-ai-system

# ── 2. Configure environment ──────────────────────────────────
cp .env.example .env

# Edit .env and fill in the required secrets:
#   SECRET_KEY          — any 32+ char random string
#   OPENAI_API_KEY      — your OpenAI API key (sk-...)
#   POSTGRES_PASSWORD   — choose a strong password
#   REDIS_PASSWORD      — choose a strong password
nano .env    # or: code .env

# ── 3. Build and start all services ──────────────────────────
docker compose up --build -d

# ── 4. Watch startup logs ─────────────────────────────────────
docker compose logs -f api

# ── 5. Verify everything is healthy ──────────────────────────
curl http://localhost:8000/api/v1/health | python -m json.tool
```

### Service URLs after startup

| Service | URL | Credentials |
|---------|-----|-------------|
| **FastAPI** (Swagger UI) | http://localhost:8000/docs | — |
| **FastAPI** (ReDoc) | http://localhost:8000/redoc | — |
| **MLflow** | http://localhost:5000 | — |
| **Prefect** | http://localhost:4200 | — |
| **Prometheus** | http://localhost:9090 | — |
| **Grafana** | http://localhost:3000 | admin / admin123 |

---

## 3. Local Development Setup

```bash
# ── 1. Create virtual environment ────────────────────────────
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# ── 2. Install all dependencies ───────────────────────────────
pip install --upgrade pip
pip install -r requirements.txt

# ── 3. Start infrastructure (Postgres + Redis) only ──────────
docker compose up postgres redis -d

# ── 4. Set environment ────────────────────────────────────────
cp .env.example .env
# Edit .env — set POSTGRES_HOST=localhost, REDIS_HOST=localhost

export $(grep -v '^#' .env | xargs)

# ── 5. Run database migrations ───────────────────────────────
cd backend
alembic upgrade head
cd ..

# ── 6. Start the FastAPI app with hot-reload ─────────────────
uvicorn backend.app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --reload \
  --reload-dir backend/

# ── 7. (Optional) Set up the demo MLflow model ───────────────
docker compose up mlflow -d
python mlops/mlflow/setup_mlflow.py
```

---

## 4. Running the Tests

```bash
# ── Install test extras ───────────────────────────────────────
pip install pytest pytest-asyncio pytest-cov pytest-mock httpx anyio

# ── Run all tests ─────────────────────────────────────────────
pytest backend/tests/ -v

# ── Unit tests only ───────────────────────────────────────────
pytest backend/tests/unit/ -v

# ── Integration tests only ────────────────────────────────────
pytest backend/tests/integration/ -v

# ── With coverage report ──────────────────────────────────────
pytest backend/tests/ \
  --cov=backend/app \
  --cov-report=html \
  --cov-report=term-missing

open htmlcov/index.html    # view coverage report

# ── Lint & format check ───────────────────────────────────────
pip install ruff
ruff check backend/
ruff format --check backend/
```

---

## 5. API Usage Examples

### POST /api/v1/ask — Run the agent

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Analyse the uploaded sales.csv and tell me the top 3 revenue drivers",
    "session_id": "my-session-001"
  }'
```

**Response:**
```json
{
  "run_id": "a1b2c3d4e5f6...",
  "session_id": "my-session-001",
  "response": "Based on the analysis of sales.csv, the top 3 revenue drivers are...",
  "tools_used": ["csv_reader_tool", "data_analysis_tool"],
  "steps": 3,
  "latency_ms": 4821.5,
  "timestamp": "2025-01-01T12:00:00Z"
}
```

### POST /api/v1/upload — Upload a dataset

```bash
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@./data/sample/sales.csv" \
  -F "session_id=my-session-001"
```

### GET /api/v1/history — Retrieve conversation history

```bash
curl "http://localhost:8000/api/v1/history?session_id=my-session-001&limit=20"
```

### DELETE /api/v1/history — Clear session

```bash
curl -X DELETE "http://localhost:8000/api/v1/history?session_id=my-session-001"
```

### POST /api/v1/predict — Direct ML prediction

```bash
curl -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "model_name": "iris_gradient_boosting",
    "model_version": "latest",
    "features": {
      "sepal length (cm)": 5.1,
      "sepal width (cm)":  3.5,
      "petal length (cm)": 1.4,
      "petal width (cm)":  0.2
    },
    "return_proba": true
  }'
```

### POST /api/v1/pipeline/run — Trigger ML pipeline

```bash
curl -X POST "http://localhost:8000/api/v1/pipeline/run?\
source_path=data/raw/sales.csv&\
target_column=revenue&\
dataset_name=sales&\
model_type=gradient_boosting"
```

---

## 6. MLOps Pipeline

### Run the full pipeline manually via Python

```python
from backend.app.pipelines.flow import ml_training_pipeline

result = ml_training_pipeline(
    source_path="./data/sample/iris.csv",
    target_column="species",
    dataset_name="iris",
    model_type="gradient_boosting",
    test_size=0.2,
    experiment_name="my-experiment",
)
print(f"Pipeline passed: {result['evaluation_passed']}")
print(f"Primary metric:  {result['primary_metric']:.4f}")
```

### DVC data versioning

```bash
# Initialize DVC (first time only)
dvc init

# Track your dataset
dvc add data/raw/sales.csv

# Push data to remote storage
cp mlops/dvc/.dvc_config .dvc/config
dvc push

# Reproduce the full pipeline
dvc repro mlops/dvc/dvc.yaml

# Compare experiment metrics
dvc metrics show
dvc metrics diff
```

### MLflow experiment tracking

```bash
# Open MLflow UI (already running via docker compose)
open http://localhost:5000

# View registered models
open http://localhost:5000/#/models

# Run the demo setup to register the Iris model
python mlops/mlflow/setup_mlflow.py
```

---

## 7. Monitoring & Dashboards

### Grafana

1. Open http://localhost:3000
2. Login: `admin` / `admin123`
3. Navigate to **Dashboards → Agentic AI → Agentic AI System**
4. The dashboard auto-refreshes every 10 seconds

Key panels:
- **Agent Requests/min** — throughput over time
- **Agent P95 Latency** — tail latency histogram
- **Tool Usage** — which tools the agent uses most
- **ML Prediction Latency** — per-model prediction speed
- **HTTP Error Rate** — 4xx/5xx trends

### Prometheus

- Metrics endpoint: http://localhost:8000/metrics
- Prometheus UI: http://localhost:9090
- Useful queries:
  ```promql
  # Request rate
  rate(http_requests_total[5m])

  # Agent p99 latency
  histogram_quantile(0.99, rate(agent_latency_seconds_bucket[5m]))

  # Active sessions
  active_sessions
  ```

---

## 8. Kubernetes Deployment

```bash
# ── 1. Build & push image ─────────────────────────────────────
docker build -t your-registry/agentic-ai:latest .
docker push your-registry/agentic-ai:latest

# ── 2. Edit the k8s manifest ─────────────────────────────────
# Update image name, secrets, and domain in:
nano infra/k8s/deployment.yaml

# ── 3. Create namespace and deploy ───────────────────────────
kubectl apply -f infra/k8s/deployment.yaml

# ── 4. Verify pods are running ───────────────────────────────
kubectl get pods -n agentic-ai
kubectl logs -n agentic-ai -l app=agentic-api -f

# ── 5. Check HPA ─────────────────────────────────────────────
kubectl get hpa -n agentic-ai
```

---

## 9. CI/CD with GitHub Actions

The pipeline (`.github/workflows/ci.yml`) runs on every push and PR:

| Job | Trigger | Duration |
|-----|---------|----------|
| **Lint** | Every push/PR | ~2 min |
| **Test** | After lint passes | ~5 min |
| **Build** | After tests pass (non-PR) | ~10 min |
| **Deploy Staging** | After build (main branch only) | ~3 min |

**Required GitHub Secrets:**

```
STAGING_HOST       — staging server IP/hostname
STAGING_USER       — SSH username
STAGING_SSH_KEY    — private SSH key (RSA or ED25519)
SLACK_BOT_TOKEN    — (optional) Slack deployment notifications
```

---

## 10. Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | ✅ | — | App secret (min 32 chars) |
| `OPENAI_API_KEY` | ✅ | — | OpenAI API key |
| `POSTGRES_PASSWORD` | ✅ | — | PostgreSQL password |
| `REDIS_PASSWORD` | — | `""` | Redis password |
| `APP_ENV` | — | `development` | `development\|staging\|production` |
| `LLM_MODEL` | — | `gpt-4o-mini` | OpenAI model name |
| `LLM_TEMPERATURE` | — | `0.0` | Sampling temperature |
| `AGENT_MAX_ITERATIONS` | — | `10` | Max agent reasoning steps |
| `MEMORY_WINDOW_K` | — | `10` | Conversation buffer size |
| `MLFLOW_TRACKING_URI` | — | `http://mlflow:5000` | MLflow server |
| `LOG_LEVEL` | — | `INFO` | `DEBUG\|INFO\|WARNING\|ERROR` |
| `MAX_UPLOAD_SIZE_MB` | — | `50` | Max file upload in MB |

---

## 11. Project Structure

```
agentic-ai-system/
├── .env.example                    # Environment variable template
├── .github/
│   └── workflows/
│       ├── ci.yml                  # Main CI/CD pipeline
│       └── security.yml            # Security scanning
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory
│   │   ├── api/v1/
│   │   │   ├── ask.py              # POST /ask, POST /predict
│   │   │   ├── upload.py           # POST /upload
│   │   │   └── history.py          # GET /history, GET /health
│   │   ├── agents/
│   │   │   ├── agent.py            # Core LangChain agent
│   │   │   ├── dependencies.py     # Agent DI factory
│   │   │   └── vector_store.py     # FAISS manager
│   │   ├── tools/
│   │   │   ├── data_analysis.py    # Pandas analysis tool
│   │   │   ├── csv_reader.py       # CSV preview tool
│   │   │   ├── ml_prediction.py    # sklearn prediction tool
│   │   │   ├── external_api.py     # HTTP API caller tool
│   │   │   └── vector_search.py    # FAISS search tool
│   │   ├── pipelines/
│   │   │   ├── flow.py             # Prefect flow (orchestrator)
│   │   │   ├── ingest.py           # Data ingestion task
│   │   │   ├── preprocess.py       # Feature engineering task
│   │   │   ├── train.py            # Model training task (MLflow)
│   │   │   └── evaluate.py         # Evaluation task (MLflow)
│   │   ├── services/
│   │   │   └── ml_service.py       # ML prediction service
│   │   ├── schemas/
│   │   │   └── agent.py            # Pydantic request/response
│   │   ├── db/
│   │   │   ├── models.py           # SQLAlchemy ORM models
│   │   │   ├── session.py          # Async DB session
│   │   │   ├── redis.py            # Redis client + memory store
│   │   │   └── migrations/env.py   # Alembic async env
│   │   └── core/
│   │       ├── config.py           # Pydantic Settings
│   │       ├── logging.py          # Structlog configuration
│   │       ├── exceptions.py       # Exception hierarchy
│   │       ├── metrics.py          # Prometheus metrics
│   │       └── security.py         # Security helpers
│   └── tests/
│       ├── conftest.py             # Shared fixtures
│       ├── unit/                   # Fast isolated tests
│       └── integration/            # End-to-end API tests
├── infra/
│   ├── docker/
│   │   ├── postgres/init.sql
│   │   ├── prometheus/prometheus.yml
│   │   └── grafana/
│   │       ├── provisioning/
│   │       └── dashboards/
│   └── k8s/deployment.yaml
├── mlops/
│   ├── dvc/
│   │   ├── dvc.yaml                # DVC pipeline stages
│   │   └── params.yaml             # Tracked hyperparameters
│   └── mlflow/
│       └── setup_mlflow.py         # One-time MLflow bootstrap
├── Dockerfile                      # Multi-stage production image
├── docker-compose.yml              # Full development stack
├── requirements.txt                # Python dependencies
└── pyproject.toml                  # Ruff + pytest + mypy config
```

---

## 12. Troubleshooting

### `DATABASE_URL` connection refused
```bash
# Ensure postgres is healthy
docker compose ps postgres
docker compose logs postgres --tail 20

# Force recreate
docker compose down -v && docker compose up -d
```

### FAISS index load error
```bash
# Remove stale index and let it regenerate
rm -rf data/faiss_index/
docker compose restart api
```

### OpenAI rate limit / authentication error
- Verify `OPENAI_API_KEY` in `.env` starts with `sk-`
- Check your OpenAI account quota at https://platform.openai.com/usage

### MLflow model not found
```bash
# Register the demo model
docker compose exec api python mlops/mlflow/setup_mlflow.py
```

### Prefect worker not executing flows
```bash
# Check worker logs
docker compose logs prefect-worker -f

# Create work pool if missing
docker compose exec prefect prefect work-pool create default-agent-pool
```

### Port conflicts
If ports 8000, 5432, 6379, 5000, or 4200 are in use:
```bash
# Check what's using the port
lsof -i :8000

# Or change ports in docker-compose.yml:
# ports:
#   - "8001:8000"   ← change host port only
```
