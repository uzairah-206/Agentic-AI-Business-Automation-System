"""
backend/app/core/metrics.py

Custom Prometheus metrics for the Agentic AI system.
All metrics are registered once at import time.
Access them from any module via: from backend.app.core.metrics import *
"""

from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram, Summary

# ── Agent metrics ─────────────────────────────────────────────

AGENT_REQUESTS_TOTAL = Counter(
    name="agent_requests_total",
    documentation="Total number of agent requests",
    labelnames=["session_id", "status"],
)

AGENT_LATENCY_SECONDS = Histogram(
    name="agent_latency_seconds",
    documentation="Agent execution latency in seconds",
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)

AGENT_STEPS_HISTOGRAM = Histogram(
    name="agent_steps_total",
    documentation="Number of reasoning steps per agent run",
    buckets=(1, 2, 3, 5, 8, 10, 15, 20),
)

AGENT_TOOLS_USED = Counter(
    name="agent_tools_used_total",
    documentation="Total tool invocations by tool name",
    labelnames=["tool_name"],
)

# ── ML metrics ────────────────────────────────────────────────

ML_PREDICTIONS_TOTAL = Counter(
    name="ml_predictions_total",
    documentation="Total ML model predictions",
    labelnames=["model_name", "model_version", "status"],
)

ML_PREDICTION_LATENCY_SECONDS = Histogram(
    name="ml_prediction_latency_seconds",
    documentation="ML prediction latency in seconds",
    labelnames=["model_name"],
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0),
)

ML_PIPELINE_RUNS_TOTAL = Counter(
    name="ml_pipeline_runs_total",
    documentation="Total ML pipeline runs",
    labelnames=["status"],
)

# ── Upload metrics ────────────────────────────────────────────

UPLOADS_TOTAL = Counter(
    name="uploads_total",
    documentation="Total file uploads",
    labelnames=["content_type", "status"],
)

UPLOAD_SIZE_BYTES = Histogram(
    name="upload_size_bytes",
    documentation="File upload sizes in bytes",
    buckets=(1024, 10240, 102400, 1048576, 10485760, 52428800),
)

# ── Memory / Cache metrics ────────────────────────────────────

REDIS_OPERATIONS_TOTAL = Counter(
    name="redis_operations_total",
    documentation="Total Redis operations",
    labelnames=["operation", "status"],
)

VECTOR_STORE_QUERIES_TOTAL = Counter(
    name="vector_store_queries_total",
    documentation="Total FAISS vector store queries",
    labelnames=["status"],
)

# ── System gauges ─────────────────────────────────────────────

ACTIVE_SESSIONS = Gauge(
    name="active_sessions",
    documentation="Number of currently active agent sessions",
)

VECTOR_STORE_DOCUMENT_COUNT = Gauge(
    name="vector_store_document_count",
    documentation="Number of documents in the FAISS vector store",
)
