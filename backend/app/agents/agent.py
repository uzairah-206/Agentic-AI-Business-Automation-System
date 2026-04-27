"""
backend/app/agents/agent.py

Agentic AI core — provider-agnostic LLM.
Supports: Ollama (local, free) | Groq (free API tier)

Set LLM_PROVIDER=ollama  (default) or LLM_PROVIDER=groq in .env
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain.schema.runnable import RunnableConfig
from langchain_core.messages import AIMessage, HumanMessage

from backend.app.agents.vector_store import VectorStoreManager
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AgentError
from backend.app.core.logging import get_logger
from backend.app.db.redis import ConversationMemoryStore
from backend.app.tools.data_analysis import data_analysis_tool
from backend.app.tools.csv_reader import csv_reader_tool
from backend.app.tools.ml_prediction import ml_prediction_tool
from backend.app.tools.external_api import external_api_tool
from backend.app.tools.vector_search import create_vector_search_tool

logger = get_logger(__name__)
settings = get_settings()

# ReAct prompt — works with ANY LLM, no function-calling API needed
REACT_PROMPT = PromptTemplate.from_template("""You are an expert AI business automation assistant.

You have access to the following tools:
{tools}

Use the following format EXACTLY:

Question: the input question you must answer
Thought: think about what to do
Action: the action to take, must be one of [{tool_names}]
Action Input: the input to the action (JSON string)
Observation: the result of the action
... (repeat Thought/Action/Action Input/Observation as needed)
Thought: I now know the final answer
Final Answer: the final answer to the original question

Relevant context from memory:
{vector_context}

Conversation history:
{chat_history}

Question: {input}
Thought: {agent_scratchpad}""")


def _build_llm() -> Any:
    """
    Build the LLM based on LLM_PROVIDER setting.
    Ollama: fully local and free.
    Groq:   free cloud API (fast inference).
    """
    provider = settings.llm_provider.lower()

    if provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError:
            raise ImportError(
                "langchain-ollama not installed. Run: pip install langchain-ollama"
            )
        logger.info("agent.llm", provider="ollama", model=settings.llm_model,
                    url=settings.ollama_base_url)
        return ChatOllama(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            temperature=settings.llm_temperature,
            num_predict=settings.llm_max_tokens,
        )

    elif provider == "groq":
        try:
            from langchain_groq import ChatGroq
        except ImportError:
            raise ImportError(
                "langchain-groq not installed. Run: pip install langchain-groq"
            )
        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. Get a free key at https://console.groq.com"
            )
        logger.info("agent.llm", provider="groq", model=settings.llm_model)
        return ChatGroq(
            model=settings.llm_model or "llama3-8b-8192",
            api_key=settings.groq_api_key,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )

    raise ValueError(
        f"Unknown LLM_PROVIDER='{provider}'. Use 'ollama' or 'groq' in .env"
    )


class AgenticAISystem:
    """
    Production agent using LangChain ReAct strategy.
    Compatible with any local or cloud LLM — no OpenAI required.
    """

    def __init__(
        self,
        memory_store: ConversationMemoryStore,
        vector_store: VectorStoreManager,
    ) -> None:
        self._memory_store = memory_store
        self._vector_store = vector_store
        self._llm = _build_llm()
        self._tools = [
            data_analysis_tool,
            csv_reader_tool,
            ml_prediction_tool,
            external_api_tool,
            create_vector_search_tool(vector_store),
        ]

    async def _fetch_vector_context(self, query: str, k: int = 3) -> str:
        try:
            results = await self._vector_store.similarity_search(query, k=k)
            if not results:
                return "No relevant context found."
            return "\n".join(
                f"[{i+1}] {doc.page_content[:300]}"
                for i, (doc, _) in enumerate(results)
            )
        except Exception as exc:
            logger.warning("agent.vector_context_failed", error=str(exc))
            return "Context retrieval unavailable."

    async def _load_chat_history(self, session_id: str) -> str:
        """Return conversation history as plain text for the ReAct prompt."""
        messages = await self._memory_store.get_messages(
            session_id, limit=settings.memory_window_k * 2
        )
        if not messages:
            return "No previous conversation."
        lines = []
        for m in messages:
            role = "Human" if m["role"] == "user" else "Assistant"
            lines.append(f"{role}: {m['content']}")
        return "\n".join(lines)

    async def run(
        self,
        query: str,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Execute the ReAct agent for *query* under *session_id*.
        Returns dict with run_id, session_id, response, tools_used, steps, latency_ms.
        """
        run_id = uuid.uuid4().hex
        session_id = session_id or uuid.uuid4().hex
        start_ts = time.monotonic()

        logger.info("agent.run_start", run_id=run_id, session_id=session_id,
                    provider=settings.llm_provider, query_preview=query[:100])

        try:
            vector_context = await self._fetch_vector_context(query)
            chat_history = await self._load_chat_history(session_id)

            agent = create_react_agent(
                llm=self._llm,
                tools=self._tools,
                prompt=REACT_PROMPT,
            )
            executor = AgentExecutor(
                agent=agent,
                tools=self._tools,
                max_iterations=settings.agent_max_iterations,
                verbose=settings.agent_verbose,
                return_intermediate_steps=True,
                handle_parsing_errors=True,
            )

            result = await executor.ainvoke(
                {
                    "input": query,
                    "chat_history": chat_history,
                    "vector_context": vector_context,
                },
                config=RunnableConfig(run_name=run_id),
            )

            response: str = result.get("output", "")
            intermediate = result.get("intermediate_steps", [])
            tools_used = [
                step[0].tool for step in intermediate if hasattr(step[0], "tool")
            ]
            steps = len(intermediate)

            await self._memory_store.append_message(session_id, "user", query)
            await self._memory_store.append_message(session_id, "assistant", response)
            await self._vector_store.add_documents(
                texts=[f"Q: {query}\nA: {response}"],
                metadatas=[{"session_id": session_id, "run_id": run_id, "type": "qa"}],
            )

            latency_ms = (time.monotonic() - start_ts) * 1000
            logger.info("agent.run_complete", run_id=run_id, steps=steps,
                        tools_used=tools_used, latency_ms=round(latency_ms, 2))

            return {
                "run_id": run_id,
                "session_id": session_id,
                "response": response,
                "tools_used": tools_used,
                "steps": steps,
                "latency_ms": round(latency_ms, 2),
            }

        except Exception as exc:
            latency_ms = (time.monotonic() - start_ts) * 1000
            logger.error("agent.run_failed", run_id=run_id, error=str(exc),
                         latency_ms=round(latency_ms, 2))
            raise AgentError(f"Agent execution failed: {exc}") from exc