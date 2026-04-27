# Agentic AI Business Automation System — Architecture

## Overview

This system is a production-ready, cloud-native **Agentic AI platform** that processes
natural language business queries, executes multi-step reasoning with tools, tracks ML
experiments, and exposes a fully monitored REST API.

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│           REST / HTTP (curl, frontend, mobile app)              │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    FASTAPI GATEWAY                              │
│   /ask  /upload  /history  /metrics  /health                   │
│   AsyncIO · Pydantic Validation · JWT Auth (optional)          │
└────┬──────────────────┬──────────────────┬───────────────────────┘
     │                  │                  │
     ▼                  ▼                  ▼
┌─────────┐    ┌──────────────┐   ┌───────────────┐
│  Agent  │    │   Services   │   │   Monitoring  │
│  Layer  │    │   Layer      │   │   Prometheus  │
│LangChain│    │ ML · Storage │   │   + Grafana   │
└────┬────┘    └──────┬───────┘   └───────────────┘
     │                │
     ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      TOOLS LAYER                                │
│  DataAnalysisTool · CSVReaderTool · MLPredictTool · APITool    │
└────┬────────────────┬─────────────────┬───────────────────────┘
     │                │                 │
     ▼                ▼                 ▼
┌──────────┐  ┌─────────────┐  ┌──────────────────┐
│PostgreSQL│  │    Redis     │  │  FAISS VectorDB  │
│  (ORM)   │  │  (Memory)   │  │  (Embeddings)    │
└──────────┘  └─────────────┘  └──────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                     MLOPS PIPELINE                              │
│  Prefect Orchestration → MLflow Tracking → DVC Versioning      │
│  Ingest → Preprocess → Train → Evaluate → Register             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    INFRA / DEPLOYMENT                           │
│        Docker Compose (dev) → Kubernetes (prod)                │
│        GitHub Actions CI/CD: Lint → Test → Build → Push        │
└─────────────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. FastAPI Gateway
- Async request handling via `asyncio`
- Pydantic v2 schemas for request/response validation
- Dependency injection for DB sessions, Redis, agent
- Prometheus `/metrics` endpoint via `prometheus-fastapi-instrumentator`

### 2. Agent System (LangChain)
- `AgentExecutor` with `OpenAI Functions` or `ReAct` strategy
- Custom tools registered via `@tool` decorator
- Short-term memory: Redis (conversation buffer)
- Long-term memory: FAISS vector store with sentence-transformers embeddings
- Planning: LangChain's structured chat agent

### 3. Tools Layer
| Tool | Purpose | Input |
|------|---------|-------|
| `DataAnalysisTool` | Pandas DataFrame stats | file path / query |
| `CSVReaderTool` | Parse + preview CSV | file path |
| `MLPredictionTool` | Run sklearn model | JSON features |
| `ExternalAPITool` | HTTP calls to 3rd party | URL + params |

### 4. ML Pipeline (Prefect + MLflow + DVC)
- **Prefect** orchestrates DAG of tasks
- **MLflow** tracks parameters, metrics, artifacts
- **DVC** versions datasets and model files
- Pipeline stages: ingest → preprocess → train → evaluate

### 5. Data Layer
- **PostgreSQL**: conversations, uploads, predictions metadata (SQLAlchemy async)
- **Redis**: per-session conversation memory, task queue
- **FAISS**: dense vector similarity search over business documents

### 6. Monitoring
- Structured JSON logging via `structlog`
- Prometheus metrics (request count, latency, agent steps)
- Grafana dashboard provisioned via docker-compose

## Design Principles
- **Clean Architecture**: domain core is framework-agnostic
- **SOLID**: each class has one responsibility
- **Dependency Injection**: no global state, testable units
- **12-Factor App**: config via env vars, logs to stdout
- **Async-first**: all I/O operations are non-blocking
