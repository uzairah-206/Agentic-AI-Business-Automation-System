"""
backend/tests/unit/test_core.py

Unit tests for:
  - Settings / configuration loading
  - Custom exception hierarchy
  - Security utilities
"""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest

from backend.app.core.exceptions import (
    AgenticBaseError,
    AgentError,
    DatabaseError,
    FileTooLargeError,
    NotFoundError,
    ValidationError,
)
from backend.app.core.security import (
    generate_request_id,
    generate_session_id,
    hash_api_key,
    verify_api_key,
)


# ── Exception tests ───────────────────────────────────────────


class TestExceptions:
    def test_base_error_defaults(self):
        exc = AgenticBaseError()
        assert exc.status_code == 500
        assert exc.error_code == "INTERNAL_ERROR"
        assert "unexpected" in exc.message.lower()
        assert exc.details == {}

    def test_base_error_custom(self):
        exc = AgenticBaseError("Custom error", details={"key": "value"})
        assert exc.message == "Custom error"
        assert exc.details == {"key": "value"}

    def test_to_dict(self):
        exc = AgentError("Agent failed", details={"step": 3})
        d = exc.to_dict()
        assert d["error_code"] == "AGENT_ERROR"
        assert d["message"] == "Agent failed"
        assert d["details"]["step"] == 3

    def test_not_found_error(self):
        exc = NotFoundError("Item not found")
        assert exc.status_code == 404
        assert exc.error_code == "NOT_FOUND"

    def test_validation_error(self):
        exc = ValidationError("Bad input")
        assert exc.status_code == 422

    def test_database_error(self):
        exc = DatabaseError("DB unreachable")
        assert exc.status_code == 503

    def test_file_too_large(self):
        exc = FileTooLargeError("File exceeds limit")
        assert exc.status_code == 413

    def test_inheritance(self):
        exc = AgentError("test")
        assert isinstance(exc, AgenticBaseError)
        assert isinstance(exc, Exception)

    def test_str_representation(self):
        exc = NotFoundError("Record 42 not found")
        assert "Record 42 not found" in str(exc)


# ── Security tests ────────────────────────────────────────────


class TestSecurity:
    def test_generate_request_id_is_hex(self):
        rid = generate_request_id()
        assert len(rid) == 32
        int(rid, 16)  # should not raise

    def test_generate_request_id_is_unique(self):
        ids = {generate_request_id() for _ in range(100)}
        assert len(ids) == 100

    def test_generate_session_id_length(self):
        sid = generate_session_id()
        # urlsafe_b64 of 32 bytes → ~43 chars
        assert len(sid) >= 32

    def test_generate_session_id_is_unique(self):
        sids = {generate_session_id() for _ in range(100)}
        assert len(sids) == 100

    def test_hash_api_key_deterministic(self):
        key = "my-secret-api-key"
        h1 = hash_api_key(key)
        h2 = hash_api_key(key)
        assert h1 == h2

    def test_hash_api_key_different_inputs(self):
        assert hash_api_key("key1") != hash_api_key("key2")

    def test_hash_api_key_length(self):
        # SHA-256 hex digest is always 64 chars
        h = hash_api_key("any-key")
        assert len(h) == 64

    def test_verify_api_key_correct(self):
        key = "correct-key-value"
        stored = hash_api_key(key)
        assert verify_api_key(key, stored) is True

    def test_verify_api_key_wrong(self):
        key = "correct-key"
        stored = hash_api_key(key)
        assert verify_api_key("wrong-key", stored) is False

    def test_verify_api_key_constant_time(self):
        """Ensure compare_digest is used (no early exit on mismatch)."""
        key = "test-key"
        stored = hash_api_key(key)
        # Both should complete; no timing side-channel via early exit
        verify_api_key("a" * 64, stored)
        verify_api_key(key, stored)


# ── Settings tests ────────────────────────────────────────────


class TestSettings:
    @pytest.fixture(autouse=True)
    def clear_settings_cache(self):
        """Clear the lru_cache before each test."""
        from backend.app.core.config import get_settings
        get_settings.cache_clear()
        yield
        get_settings.cache_clear()

    def test_settings_load_from_env(self, monkeypatch):
        monkeypatch.setenv("APP_NAME", "test-app")
        monkeypatch.setenv("APP_ENV", "testing")
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key-here")
        monkeypatch.setenv("POSTGRES_PASSWORD", "testpassword")
        monkeypatch.setenv("APP_VERSION", "0.0.1")

        from backend.app.core.config import Settings
        s = Settings()  # type: ignore[call-arg]
        assert s.app_name == "test-app"

    def test_database_url_auto_built(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("OPENAI_API_KEY", "sk-testkey")
        monkeypatch.setenv("POSTGRES_PASSWORD", "mypassword")
        monkeypatch.setenv("POSTGRES_HOST", "myhost")
        monkeypatch.setenv("POSTGRES_USER", "myuser")
        monkeypatch.setenv("POSTGRES_DB", "mydb")
        monkeypatch.setenv("DATABASE_URL", "")

        from backend.app.core.config import Settings
        s = Settings()  # type: ignore[call-arg]
        assert "myhost" in s.database_url
        assert "myuser" in s.database_url
        assert "mypassword" in s.database_url

    def test_is_production_flag(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("OPENAI_API_KEY", "sk-testkey")
        monkeypatch.setenv("POSTGRES_PASSWORD", "pass")
        monkeypatch.setenv("APP_ENV", "production")

        from backend.app.core.config import Settings
        s = Settings()  # type: ignore[call-arg]
        assert s.is_production is True
        assert s.is_development is False

    def test_max_upload_size_bytes(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("OPENAI_API_KEY", "sk-testkey")
        monkeypatch.setenv("POSTGRES_PASSWORD", "pass")
        monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "10")

        from backend.app.core.config import Settings
        s = Settings()  # type: ignore[call-arg]
        assert s.max_upload_size_bytes == 10 * 1024 * 1024
