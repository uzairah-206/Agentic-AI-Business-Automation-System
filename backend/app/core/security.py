"""
backend/app/core/security.py

Lightweight security helpers:
- API key verification (for simple deployments)
- Request ID generation
- Rate-limit header helpers
"""

from __future__ import annotations

import hashlib
import secrets
import uuid


def generate_request_id() -> str:
    """Return a unique request identifier (UUID4 hex)."""
    return uuid.uuid4().hex


def generate_session_id() -> str:
    """Return a cryptographically secure random session identifier."""
    return secrets.token_urlsafe(32)


def hash_api_key(raw_key: str) -> str:
    """Return a SHA-256 hex digest of *raw_key* for safe storage."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    """Constant-time comparison of a raw API key against its stored hash."""
    return secrets.compare_digest(hash_api_key(raw_key), stored_hash)
