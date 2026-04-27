"""
backend/app/schemas/agent.py

Pydantic v2 request/response schemas for the agent API.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ── Request Schemas ───────────────────────────────────────────


class AskRequest(BaseModel):
    """POST /ask — run the agent on a natural-language query."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="Natural language query for the agent.",
        examples=["Analyse the sales.csv file and summarise the top 5 revenue drivers."],
    )
    session_id: str | None = Field(
        default=None,
        max_length=64,
        description="Conversation session ID. Omit to start a new session.",
    )
    stream: bool = Field(
        default=False,
        description="Reserved for future streaming support.",
    )

    @field_validator("query")
    @classmethod
    def strip_query(cls, v: str) -> str:
        return v.strip()


class UploadRequest(BaseModel):
    """Metadata returned after a file upload (body is multipart form)."""

    session_id: str | None = None


# ── Response Schemas ──────────────────────────────────────────


class AskResponse(BaseModel):
    """Response from POST /ask."""

    run_id: str
    session_id: str
    response: str
    tools_used: list[str] = Field(default_factory=list)
    steps: int = 0
    latency_ms: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UploadResponse(BaseModel):
    """Response from POST /upload."""

    file_id: str
    original_filename: str
    stored_path: str
    file_size_bytes: int
    content_type: str
    row_count: int | None = None
    column_count: int | None = None
    columns: list[str] | None = None
    session_id: str
    created_at: datetime


class MessageSchema(BaseModel):
    """A single message in conversation history."""

    role: str
    content: str


class HistoryResponse(BaseModel):
    """Response from GET /history."""

    session_id: str
    messages: list[MessageSchema]
    total_messages: int


class HealthResponse(BaseModel):
    """Response from GET /health."""

    status: str
    app_name: str
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: dict[str, str] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    error_code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PredictionRequest(BaseModel):
    """POST /predict — direct ML prediction endpoint."""

    model_name: str = Field(..., min_length=1, max_length=128)
    model_version: str = Field(default="latest", max_length=32)
    features: dict[str, Any] = Field(..., min_length=1)
    return_proba: bool = False
    session_id: str | None = None


class PredictionResponse(BaseModel):
    """Response from POST /predict."""

    model_name: str
    model_version: str
    prediction: list[Any]
    probabilities: list[Any] | None = None
    confidence: float | None = None
    latency_ms: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
