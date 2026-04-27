"""
backend/app/api/v1/history.py

GET  /api/v1/history  — retrieve conversation history for a session.
GET  /api/v1/health   — system health check.
POST /api/v1/pipeline — trigger the ML training pipeline.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.db.redis import ConversationMemoryStore, get_redis
from backend.app.schemas.agent import HealthResponse, HistoryResponse, MessageSchema

router = APIRouter(tags=["History & Health"])
logger = get_logger(__name__)
settings = get_settings()


@router.get(
    "/history",
    response_model=HistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve conversation history",
    description="Fetch all messages stored in Redis for the given session ID.",
)
async def get_history(
    session_id: Annotated[str, Query(min_length=1, max_length=64, description="Session ID")],
    limit: Annotated[int, Query(ge=1, le=500, description="Max messages to return")] = 50,
    redis: Annotated[Redis, Depends(get_redis)] = None,
) -> HistoryResponse:
    """Return the conversation history for *session_id* from Redis."""
    memory = ConversationMemoryStore(redis)
    try:
        messages = await memory.get_messages(session_id, limit=limit)
    except Exception as exc:
        logger.error("api.history.error", session_id=session_id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "CACHE_ERROR", "message": str(exc)},
        )

    return HistoryResponse(
        session_id=session_id,
        messages=[MessageSchema(role=m["role"], content=m["content"]) for m in messages],
        total_messages=len(messages),
    )


@router.delete(
    "/history",
    status_code=status.HTTP_200_OK,
    summary="Clear conversation history",
    description="Delete all messages for a session from Redis.",
)
async def clear_history(
    session_id: Annotated[str, Query(min_length=1, max_length=64)],
    redis: Annotated[Redis, Depends(get_redis)] = None,
) -> None:
    """Delete Redis conversation memory for *session_id*."""
    memory = ConversationMemoryStore(redis)
    await memory.clear_session(session_id)
    logger.info("api.history.cleared", session_id=session_id)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="System health check",
    description="Returns the health status of the application and its downstream dependencies.",
)
async def health_check(
    redis: Annotated[Redis, Depends(get_redis)] = None,
) -> HealthResponse:
    """Liveness + readiness probe for Kubernetes and load balancers."""
    from backend.app.db.session import engine

    services: dict[str, str] = {}

    # Check PostgreSQL
    try:
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        services["postgres"] = "healthy"
    except Exception as exc:
        services["postgres"] = f"unhealthy: {exc}"

    # Check Redis
    try:
        await redis.ping()
        services["redis"] = "healthy"
    except Exception as exc:
        services["redis"] = f"unhealthy: {exc}"

    # Determine overall status
    overall = "healthy" if all(v == "healthy" for v in services.values()) else "degraded"

    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        services=services,
    )


@router.post(
    "/pipeline/run",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger ML training pipeline",
    description="Asynchronously kick off the full ingest → train → evaluate pipeline.",
    tags=["MLOps"],
)
async def trigger_pipeline(
    source_path: Annotated[str, Query(description="Path to the dataset file")],
    target_column: Annotated[str, Query(description="Name of the target column")],
    dataset_name: Annotated[str, Query(description="Logical dataset name")] = "dataset",
    model_type: Annotated[str, Query(description="Model type to train")] = "gradient_boosting",
) -> dict:
    """Trigger the Prefect ML pipeline asynchronously."""
    from prefect.deployments import run_deployment

    try:
        flow_run = await run_deployment(
            name="ml-training-pipeline/default",
            parameters={
                "source_path": source_path,
                "target_column": target_column,
                "dataset_name": dataset_name,
                "model_type": model_type,
            },
            timeout=0,  # fire-and-forget
        )
        return {
            "status": "accepted",
            "flow_run_id": str(flow_run.id),
            "message": "Pipeline triggered. Check Prefect UI for progress.",
        }
    except Exception as exc:
        logger.error("api.pipeline.trigger_failed", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "PIPELINE_ERROR", "message": str(exc)},
        )
