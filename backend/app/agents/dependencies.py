"""
backend/app/agents/dependencies.py

FastAPI dependency providers for the agent system.
"""

from __future__ import annotations

from functools import lru_cache

from redis.asyncio import Redis

from backend.app.agents.agent import AgenticAISystem
from backend.app.agents.vector_store import get_vector_store
from backend.app.db.redis import ConversationMemoryStore


async def get_agent(redis: Redis) -> AgenticAISystem:
    """
    Construct and return an AgenticAISystem instance.

    Usage in a route:
        @router.post("/ask")
        async def ask(
            redis: Redis = Depends(get_redis),
            ...
        ):
            agent = await get_agent(redis)
            ...
    """
    memory_store = ConversationMemoryStore(redis)
    vector_store = await get_vector_store()
    return AgenticAISystem(memory_store=memory_store, vector_store=vector_store)
