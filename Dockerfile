# ============================================================
# Agentic AI System — Optimised Multi-Stage Dockerfile
# Stage 1: builder  (compile deps, reduce final image size)
# Stage 2: runtime  (slim production image)
# ============================================================

# ── Stage 1: Builder ─────────────────────────────────────────
FROM python:3.11-slim AS builder

# Build-time deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Copy and install Python dependencies into a virtual environment
# (wheels are cached in a layer separate from source code)
COPY requirements.txt .

RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip wheel && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ── Stage 2: Runtime ─────────────────────────────────────────
FROM python:3.11-slim AS runtime

LABEL maintainer="Agentic AI Team <team@example.com>" \
      version="1.0.0" \
      description="Agentic AI Business Automation System"

# Runtime-only system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root application user
RUN groupadd --gid 1001 appgroup && \
    useradd  --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONFAULTHANDLER=1

WORKDIR /app

# Copy application source
COPY --chown=appuser:appgroup backend/ ./backend/
COPY --chown=appuser:appgroup .env.example ./.env.example

# Create runtime directories and set permissions
RUN mkdir -p \
        /app/data/uploads \
        /app/data/raw \
        /app/data/processed \
        /app/data/artifacts \
        /app/data/faiss_index \
        /app/models \
        /app/mlruns \
    && chown -R appuser:appgroup /app/data /app/models /app/mlruns

USER appuser

# Expose the API port
EXPOSE 8000

# Healthcheck — polls the /health endpoint every 30 seconds
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Default command: run uvicorn with 4 workers
CMD ["uvicorn", "backend.app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4", \
     "--loop", "uvloop", \
     "--http", "httptools", \
     "--access-log", \
     "--log-level", "info"]
