# backend/tests/conftest.py
"""
Shared pytest configuration and fixtures.
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

# ── Configure environment BEFORE any app module is imported ───
os.environ.setdefault("APP_NAME",           "agentic-ai-system")
os.environ.setdefault("APP_ENV",            "testing")
os.environ.setdefault("APP_VERSION",        "0.0.1")
os.environ.setdefault("DEBUG",              "true")
os.environ.setdefault("SECRET_KEY",         "test-secret-key-32chars-minimum!!!")
os.environ.setdefault("OPENAI_API_KEY",     "sk-test-placeholder-key-00000000000")
os.environ.setdefault("LLM_MODEL",          "gpt-4o-mini")
os.environ.setdefault("LLM_TEMPERATURE",    "0.0")
os.environ.setdefault("LLM_MAX_TOKENS",     "512")
os.environ.setdefault("POSTGRES_HOST",      "localhost")
os.environ.setdefault("POSTGRES_PORT",      "5432")
os.environ.setdefault("POSTGRES_DB",        "test_db")
os.environ.setdefault("POSTGRES_USER",      "test_user")
os.environ.setdefault("POSTGRES_PASSWORD",  "test_password")
os.environ.setdefault("REDIS_HOST",         "localhost")
os.environ.setdefault("REDIS_PORT",         "6379")
os.environ.setdefault("REDIS_PASSWORD",     "")
os.environ.setdefault("MLFLOW_TRACKING_URI","http://localhost:5000")
os.environ.setdefault("UPLOAD_DIR",         "/tmp/test_uploads")
os.environ.setdefault("FAISS_INDEX_PATH",   "/tmp/test_faiss")
os.environ.setdefault("LOG_LEVEL",          "WARNING")
os.environ.setdefault("LOG_FORMAT",         "text")
os.environ.setdefault("AGENT_MAX_ITERATIONS","5")


# ── Clear settings cache before each test module ──────────────
@pytest.fixture(autouse=True, scope="session")
def clear_lru_cache():
    from backend.app.core.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# ── Shared test data ──────────────────────────────────────────
@pytest.fixture(scope="session")
def sample_messages():
    return [
        {"role": "user",      "content": "What is the revenue trend?"},
        {"role": "assistant", "content": "Based on the data, revenue grew 12% YoY."},
        {"role": "user",      "content": "Which product drove the most growth?"},
        {"role": "assistant", "content": "Product A contributed 65% of growth."},
    ]


@pytest.fixture
def mock_redis():
    """Return a fully-mocked async Redis client."""
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    client.get  = AsyncMock(return_value=None)
    client.set  = AsyncMock(return_value=True)
    client.delete = AsyncMock(return_value=1)
    client.lrange = AsyncMock(return_value=[])
    client.rpush  = AsyncMock(return_value=1)
    client.expire = AsyncMock(return_value=True)
    client.pipeline = MagicMock(return_value=AsyncMock(
        execute=AsyncMock(return_value=[1, True]),
        __aenter__=AsyncMock(return_value=MagicMock(
            rpush=AsyncMock(),
            expire=AsyncMock(),
            execute=AsyncMock(return_value=[1, True]),
        )),
        __aexit__=AsyncMock(return_value=False),
    ))
    client.aclose = AsyncMock()
    return client


@pytest.fixture
def mock_db_session():
    """Return a fully-mocked async SQLAlchemy session."""
    session = AsyncMock()
    session.add    = MagicMock()
    session.flush  = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close  = AsyncMock()
    session.execute = AsyncMock(return_value=MagicMock(
        scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[]))),
        scalar_one_or_none=MagicMock(return_value=None),
    ))
    return session
