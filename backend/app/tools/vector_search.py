"""
backend/app/tools/vector_search.py

LangChain tool: Semantic similarity search over FAISS vector store.
Injected with the VectorStoreManager at runtime (not a module-level singleton).
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from langchain.tools import Tool

from backend.app.agents.vector_store import VectorStoreManager
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


def _make_sync_search(vector_store: VectorStoreManager):
    """Return a sync callable wrapping the async similarity_search."""

    def _search(input_json: str) -> str:
        try:
            params: dict[str, Any] = json.loads(input_json)
        except json.JSONDecodeError as exc:
            return json.dumps({"error": f"Invalid JSON: {exc}"})

        query: str = params.get("query", "")
        k: int = int(params.get("k", 5))

        if not query:
            return json.dumps({"error": "query is required"})

        try:
            results = asyncio.get_event_loop().run_until_complete(
                vector_store.similarity_search(query, k=k)
            )
            hits = [
                {
                    "content": doc.page_content[:500],
                    "metadata": doc.metadata,
                    "score": round(float(score), 4),
                }
                for doc, score in results
            ]
            logger.info("tool.vector_search", query=query[:80], hits=len(hits))
            return json.dumps({"query": query, "results": hits})
        except Exception as exc:
            logger.error("tool.vector_search_failed", error=str(exc))
            return json.dumps({"error": f"Search failed: {exc}"})

    return _search


def create_vector_search_tool(vector_store: VectorStoreManager) -> Tool:
    """
    Factory: create a LangChain Tool backed by *vector_store*.

    Returns a Tool instance ready to be added to an AgentExecutor.
    """
    return Tool(
        name="vector_search_tool",
        func=_make_sync_search(vector_store),
        description=(
            "Search long-term memory and past business context using semantic similarity. "
            "Input: JSON string with 'query' (str) and optional 'k' (int, default 5). "
            "Returns the most relevant stored documents."
        ),
    )
