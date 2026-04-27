"""
backend/app/api/v1/ask.py

POST /api/v1/ask  — run the agent on a natural-language query.
POST /api/v1/predict — direct ML prediction endpoint.
"""

from __future__ import annotations

import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agents.agent import AgenticAISystem
from backend.app.agents.dependencies import get_agent
from backend.app.core.exceptions import AgentError
from backend.app.core.logging import get_logger
from backend.app.core.security import generate_session_id
from backend.app.db.models import AgentRun, PredictionLog
from backend.app.db.redis import get_redis
from backend.app.db.session import get_db
from backend.app.schemas.agent import (
    AskRequest,
    AskResponse,
    PredictionRequest,
    PredictionResponse,
)
from backend.app.services.ml_service import MLService

router = APIRouter(tags=["Agent"])
logger = get_logger(__name__)


@router.post(
    "/ask",
    response_model=AskResponse,
    status_code=status.HTTP_200_OK,
    summary="Run the AI agent on a business query",
    description=(
        "Submit a natural-language query. The agent will plan, "
        "select the appropriate tools, execute multi-step reasoning, "
        "and return a structured response."
    ),
)
async def ask(
    request: AskRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> AskResponse:
    """Execute the agentic AI system on the given query."""
    session_id = request.session_id or generate_session_id()

    # Build agent (injects memory_store + vector_store)
    agent: AgenticAISystem = await get_agent(redis)

    # Log agent run start to DB
    run_record = AgentRun(
        session_id=session_id,
        query=request.query,
        status="pending",
    )
    db.add(run_record)
    await db.flush()

    try:
        result = await agent.run(query=request.query, session_id=session_id)

        # Update DB record with results
        run_record.response = result["response"]
        run_record.tools_used = result["tools_used"]
        run_record.steps = result["steps"]
        run_record.latency_ms = result["latency_ms"]
        run_record.status = "success"

        logger.info(
            "api.ask.success",
            session_id=session_id,
            run_id=result["run_id"],
            steps=result["steps"],
        )

        return AskResponse(
            run_id=result["run_id"],
            session_id=session_id,
            response=result["response"],
            tools_used=result["tools_used"],
            steps=result["steps"],
            latency_ms=result["latency_ms"],
        )

    except AgentError as exc:
        run_record.status = "error"
        run_record.error_message = str(exc)
        logger.error("api.ask.agent_error", error=str(exc), session_id=session_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": exc.error_code, "message": exc.message},
        )
    except Exception as exc:
        run_record.status = "error"
        run_record.error_message = str(exc)
        logger.error("api.ask.unexpected_error", error=str(exc), session_id=session_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "INTERNAL_ERROR", "message": "An unexpected error occurred."},
        )


@router.post(
    "/predict",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Run a direct ML model prediction",
    description="Call a registered scikit-learn model directly without invoking the full agent.",
)
async def predict(
    request: PredictionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PredictionResponse:
    """Directly call a registered ML model for prediction."""
    session_id = request.session_id or generate_session_id()
    start_ts = time.monotonic()

    try:
        ml_service = MLService()
        result = await ml_service.predict(
            model_name=request.model_name,
            model_version=request.model_version,
            features=request.features,
            return_proba=request.return_proba,
        )

        latency_ms = round((time.monotonic() - start_ts) * 1000, 2)

        # Persist prediction log
        log_entry = PredictionLog(
            model_name=request.model_name,
            model_version=request.model_version,
            input_features=request.features,
            prediction={"values": result["prediction"]},
            confidence=result.get("confidence"),
            latency_ms=latency_ms,
            session_id=session_id,
        )
        db.add(log_entry)

        return PredictionResponse(
            model_name=request.model_name,
            model_version=request.model_version,
            prediction=result["prediction"],
            probabilities=result.get("probabilities"),
            confidence=result.get("confidence"),
            latency_ms=latency_ms,
        )

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "MODEL_NOT_FOUND", "message": str(exc)},
        )
    except Exception as exc:
        logger.error("api.predict.error", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "PREDICTION_ERROR", "message": str(exc)},
        )
