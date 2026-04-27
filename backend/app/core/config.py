"""
backend/app/core/config.py

Application configuration via Pydantic Settings (v2).
All values are read from environment variables / .env file.
No hardcoded secrets anywhere in the codebase.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central settings object.
    Loaded once and cached via get_settings().
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────
    app_name: str = "agentic-ai-system"
    app_env: str = Field("development", pattern="^(development|staging|production)$")
    app_version: str = "1.0.0"
    debug: bool = False
    secret_key: str = Field(..., min_length=32)

    # ── FastAPI ──────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [item.strip() for item in v.split(",")]
        return v

    # ── LLM Provider ─────────────────────────────────────────
    llm_provider: str = Field("ollama", pattern="^(ollama|groq)$")
    llm_model: str = "llama3.1"
    llm_temperature: float = Field(0.0, ge=0.0, le=2.0)
    llm_max_tokens: int = Field(2048, gt=0)

    # ── Ollama (local, free) ──────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"

    # ── Groq (free API tier) ──────────────────────────────────
    groq_api_key: str = ""

    # ── PostgreSQL ───────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentic_db"
    postgres_user: str = "agentic_user"
    postgres_password: str = Field(..., min_length=8)
    database_url: str = ""

    @model_validator(mode="after")
    def build_database_url(self) -> "Settings":
        if not self.database_url:
            self.database_url = (
                f"postgresql+asyncpg://{self.postgres_user}:"
                f"{self.postgres_password}@{self.postgres_host}:"
                f"{self.postgres_port}/{self.postgres_db}"
            )
        return self

    # ── Redis ─────────────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_url: str = ""
    redis_ttl_seconds: int = 86400

    @model_validator(mode="after")
    def build_redis_url(self) -> "Settings":
        if not self.redis_url:
            auth = f":{self.redis_password}@" if self.redis_password else ""
            self.redis_url = f"redis://{auth}{self.redis_host}:{self.redis_port}/0"
        return self

    # ── FAISS ─────────────────────────────────────────────────
    faiss_index_path: Path = Path("./data/faiss_index")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # ── MLflow ────────────────────────────────────────────────
    mlflow_tracking_uri: str = "http://localhost:5000"
    mlflow_experiment_name: str = "agentic-ai-experiments"
    mlflow_artifact_root: str = "./mlruns"

    # ── Prefect ───────────────────────────────────────────────
    prefect_api_url: str = "http://localhost:4200/api"

    # ── Logging ───────────────────────────────────────────────
    log_level: str = Field("INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    log_format: str = Field("json", pattern="^(json|text)$")

    # ── File Upload ───────────────────────────────────────────
    upload_dir: Path = Path("./data/uploads")
    max_upload_size_mb: int = Field(50, gt=0)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    # ── Agent ─────────────────────────────────────────────────
    agent_max_iterations: int = Field(10, ge=1, le=50)
    agent_verbose: bool = True
    memory_window_k: int = Field(10, ge=1)

    # ── Derived helpers ───────────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the cached Settings singleton.
    Use as a FastAPI dependency: Depends(get_settings)
    """
    return Settings()  # type: ignore[call-arg]