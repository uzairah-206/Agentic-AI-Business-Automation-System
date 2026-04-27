"""
backend/app/main.py

FastAPI application factory.
Configures middleware, exception handlers, routers, and startup/shutdown hooks.
"""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from backend.app.api.v1 import ask, history, upload
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AgenticBaseError
from backend.app.core.logging import configure_logging, get_logger
from backend.app.db.session import engine
from backend.app.db.models import Base

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


# ── Lifespan ──────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown hooks."""
    # ── Startup ───────────────────────────────────────────────
    logger.info(
        "app.startup",
        name=settings.app_name,
        version=settings.app_version,
        env=settings.app_env,
        debug=settings.debug,
    )

    # Ensure upload directory exists
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.faiss_index_path.mkdir(parents=True, exist_ok=True)

    # Run DB migrations (create tables if they don't exist)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("app.db_tables_ready")
    except Exception as exc:
        logger.warning("app.db_tables_failed", error=str(exc))

    # Pre-load the vector store index
    try:
        from backend.app.agents.vector_store import get_vector_store
        await get_vector_store()
        logger.info("app.vector_store_ready")
    except Exception as exc:
        logger.warning("app.vector_store_failed", error=str(exc))

    logger.info("app.ready")
    yield

    # ── Shutdown ──────────────────────────────────────────────
    logger.info("app.shutdown")
    await engine.dispose()


# ── Application factory ───────────────────────────────────────


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Agentic AI Business Automation System",
        description=(
            "Production-ready Agentic AI platform with LangChain, MLflow, "
            "Prefect, FAISS, Redis, and PostgreSQL."
        ),
        version=settings.app_version,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ── Middleware ────────────────────────────────────────────

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # GZip compression for responses > 1KB
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Request ID + structured logging middleware
    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex)
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            path=request.url.path,
            method=request.method,
        )

        start_ts = time.monotonic()
        response = await call_next(request)
        duration_ms = round((time.monotonic() - start_ts) * 1000, 2)

        logger.info(
            "http.request",
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-ms"] = str(duration_ms)
        return response

    # ── Exception Handlers ────────────────────────────────────

    @app.exception_handler(AgenticBaseError)
    async def agentic_exception_handler(
        request: Request, exc: AgenticBaseError
    ) -> JSONResponse:
        logger.warning(
            "app.domain_error",
            error_code=exc.error_code,
            message=exc.message,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("app.unhandled_error", error=str(exc), exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
                "details": {},
            },
        )

    # ── Prometheus metrics ────────────────────────────────────
    Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=False,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/metrics", "/health"],
        inprogress_name="http_requests_inprogress",
        inprogress_labels=True,
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

    # ── Routers ───────────────────────────────────────────────
    prefix = settings.api_prefix
    app.include_router(ask.router, prefix=prefix)
    app.include_router(upload.router, prefix=prefix)
    app.include_router(history.router, prefix=prefix)

    # ── Root ──────────────────────────────────────────────────
    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, Any]:
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "docs": "/docs",
        }

    return app


# ── WSGI entry-point ──────────────────────────────────────────
app = create_app()
