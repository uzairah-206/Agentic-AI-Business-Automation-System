"""
backend/app/db/redis.py

Async Redis client manager using redis-py.
Provides:
  - connection pool singleton
  - get_redis() FastAPI dependency
  - ConversationMemoryStore for agent short-term memory
"""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from typing import Any

import redis.asyncio as aioredis
from redis.asyncio import ConnectionPool, Redis

from backend.app.core.config import get_settings
from backend.app.core.exceptions import CacheError
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# ── Singleton connection pool ─────────────────────────────────

_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            settings.redis_url,
            max_connections=20,
            decode_responses=True,
        )
        logger.info("redis.pool_created", url=settings.redis_url)
    return _pool


async def get_redis() -> AsyncGenerator[Redis, None]:
    """FastAPI dependency that yields an async Redis client."""
    client: Redis = aioredis.Redis(connection_pool=get_pool())
    try:
        yield client
    finally:
        await client.aclose()


# ── Conversation Memory Store ─────────────────────────────────


class ConversationMemoryStore:
    """
    Wraps Redis to store / retrieve conversation message history.
    Each session is stored as a JSON list under key
    'memory:<session_id>'.
    """

    KEY_PREFIX = "memory:"

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    def _key(self, session_id: str) -> str:
        return f"{self.KEY_PREFIX}{session_id}"

    async def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        ttl: int | None = None,
    ) -> None:
        """Append a message dict to the session list."""
        key = self._key(session_id)
        message = json.dumps({"role": role, "content": content})
        try:
            pipe = self._redis.pipeline()
            pipe.rpush(key, message)
            pipe.expire(key, ttl or settings.redis_ttl_seconds)
            await pipe.execute()
        except Exception as exc:
            raise CacheError(f"Failed to store message: {exc}") from exc

    async def get_messages(
        self,
        session_id: str,
        limit: int | None = None,
    ) -> list[dict[str, str]]:
        """Return messages for the session, optionally the last *limit*."""
        key = self._key(session_id)
        try:
            raw: list[str] = await self._redis.lrange(key, 0, -1)
            messages = [json.loads(m) for m in raw]
            if limit:
                messages = messages[-limit:]
            return messages
        except Exception as exc:
            raise CacheError(f"Failed to retrieve messages: {exc}") from exc

    async def clear_session(self, session_id: str) -> None:
        """Delete the entire conversation history for a session."""
        try:
            await self._redis.delete(self._key(session_id))
        except Exception as exc:
            raise CacheError(f"Failed to clear session: {exc}") from exc

    async def set_value(
        self, key: str, value: Any, ttl: int | None = None
    ) -> None:
        """Generic key→value setter with optional TTL."""
        try:
            await self._redis.set(
                key,
                json.dumps(value),
                ex=ttl or settings.redis_ttl_seconds,
            )
        except Exception as exc:
            raise CacheError(f"Failed to set value: {exc}") from exc

    async def get_value(self, key: str) -> Any | None:
        """Generic key→value getter. Returns None if not found."""
        try:
            raw = await self._redis.get(key)
            return json.loads(raw) if raw is not None else None
        except Exception as exc:
            raise CacheError(f"Failed to get value: {exc}") from exc
