"""
backend/app/core/exceptions.py

Custom exception hierarchy for the Agentic AI system.
All domain exceptions inherit from AgenticBaseError so they
can be caught uniformly in the FastAPI exception handlers.
"""

from __future__ import annotations

from typing import Any


class AgenticBaseError(Exception):
    """Root exception for all application-level errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str = "An unexpected error occurred.",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


# ── HTTP / Validation ─────────────────────────────────────────


class ValidationError(AgenticBaseError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class NotFoundError(AgenticBaseError):
    status_code = 404
    error_code = "NOT_FOUND"


class UnauthorizedError(AgenticBaseError):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(AgenticBaseError):
    status_code = 403
    error_code = "FORBIDDEN"


class ConflictError(AgenticBaseError):
    status_code = 409
    error_code = "CONFLICT"


# ── Agent ─────────────────────────────────────────────────────


class AgentError(AgenticBaseError):
    status_code = 500
    error_code = "AGENT_ERROR"


class AgentTimeoutError(AgentError):
    status_code = 504
    error_code = "AGENT_TIMEOUT"


class AgentToolError(AgentError):
    status_code = 500
    error_code = "TOOL_ERROR"


class AgentMemoryError(AgentError):
    status_code = 500
    error_code = "MEMORY_ERROR"


# ── ML / Data ─────────────────────────────────────────────────


class MLPipelineError(AgenticBaseError):
    status_code = 500
    error_code = "ML_PIPELINE_ERROR"


class ModelNotFoundError(AgenticBaseError):
    status_code = 404
    error_code = "MODEL_NOT_FOUND"


class DataIngestionError(AgenticBaseError):
    status_code = 422
    error_code = "DATA_INGESTION_ERROR"


class InvalidFileError(AgenticBaseError):
    status_code = 400
    error_code = "INVALID_FILE"


class FileTooLargeError(AgenticBaseError):
    status_code = 413
    error_code = "FILE_TOO_LARGE"


# ── Infrastructure ────────────────────────────────────────────


class DatabaseError(AgenticBaseError):
    status_code = 503
    error_code = "DATABASE_ERROR"


class CacheError(AgenticBaseError):
    status_code = 503
    error_code = "CACHE_ERROR"


class ExternalAPIError(AgenticBaseError):
    status_code = 502
    error_code = "EXTERNAL_API_ERROR"
