"""
backend/app/agents/vector_store.py

FAISS-backed vector store for long-term agent memory.
Uses sentence-transformers to embed text chunks.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AgentMemoryError
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class VectorStoreManager:
    """
    Manages a persistent FAISS index.

    - load_or_create(): load from disk or initialise empty index
    - add_documents(): embed & upsert new documents
    - similarity_search(): query top-k nearest neighbours
    - persist(): save index to disk
    """

    def __init__(self) -> None:
        self._embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self._index_path = settings.faiss_index_path
        self._store: FAISS | None = None

    @property
    def store(self) -> FAISS:
        if self._store is None:
            raise AgentMemoryError("Vector store not initialised. Call load_or_create().")
        return self._store

    async def load_or_create(self) -> None:
        """Load existing FAISS index from disk, or create a new empty one."""
        index_file = Path(self._index_path) / "index.faiss"
        if index_file.exists():
            logger.info("vector_store.loading", path=str(self._index_path))
            self._store = FAISS.load_local(
                str(self._index_path),
                self._embeddings,
                allow_dangerous_deserialization=True,
            )
            logger.info("vector_store.loaded")
        else:
            logger.info("vector_store.creating_new")
            # Seed with a placeholder document so FAISS initialises its index
            seed_doc = Document(
                page_content="System initialised.",
                metadata={"source": "system", "type": "seed"},
            )
            self._store = FAISS.from_documents([seed_doc], self._embeddings)
            await self.persist()
            logger.info("vector_store.created")

    async def add_documents(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        """Embed *texts* and add them to the store. Returns document IDs."""
        try:
            docs = [
                Document(
                    page_content=text,
                    metadata=meta or {},
                )
                for text, meta in zip(texts, metadatas or [{}] * len(texts))
            ]
            ids = self.store.add_documents(docs)
            await self.persist()
            logger.info("vector_store.documents_added", count=len(docs))
            return ids
        except Exception as exc:
            raise AgentMemoryError(f"Failed to add documents: {exc}") from exc

    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        score_threshold: float = 0.0,
    ) -> list[tuple[Document, float]]:
        """Return the top-k most relevant documents with similarity scores."""
        try:
            results = self.store.similarity_search_with_score(query, k=k)
            # FAISS returns L2 distance; filter by threshold if desired
            return [(doc, score) for doc, score in results if score <= score_threshold or score_threshold == 0.0]
        except Exception as exc:
            raise AgentMemoryError(f"Similarity search failed: {exc}") from exc

    async def persist(self) -> None:
        """Save the current FAISS index to disk."""
        try:
            os.makedirs(self._index_path, exist_ok=True)
            self.store.save_local(str(self._index_path))
            logger.debug("vector_store.persisted", path=str(self._index_path))
        except Exception as exc:
            raise AgentMemoryError(f"Failed to persist vector store: {exc}") from exc


# ── Module-level singleton ────────────────────────────────────
_vector_store_manager: VectorStoreManager | None = None


async def get_vector_store() -> VectorStoreManager:
    """Return (and lazily initialise) the module-level VectorStoreManager."""
    global _vector_store_manager
    if _vector_store_manager is None:
        _vector_store_manager = VectorStoreManager()
        await _vector_store_manager.load_or_create()
    return _vector_store_manager
