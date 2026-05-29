"""Agent orchestrator — coordinates RAG retrieval and web search."""
from __future__ import annotations

import logging
from typing import Any

from app.agents.web_search import WebSearchAgent, WebSearchResult
from app.core.config import Settings
from app.core.retriever import RAGRetriever
from app.core.llm import LLMClient
from app.evaluation.faithfulness import faithfulness_score
from app.evaluation.latency import Timer
from app.evaluation.relevance import context_relevance_score
from app.rag.citation import compact_citations

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Runs the full query pipeline: RAG retrieval + optional web search + LLM synthesis."""

    def __init__(self, web_search_agent: WebSearchAgent | None = None) -> None:
        self._web_search_agent = web_search_agent or WebSearchAgent()

    def run(
        self,
        query: str,
        retriever: RAGRetriever,
        llm: LLMClient,
        settings: Settings,
        retrieval_query: str | None = None,
        metadata_filter: dict[str, Any] | None = None,
        web_search_enabled: bool = True,
        top_k: int | None = None,
        answer_mode: str = "medium",
    ) -> dict[str, Any]:
        """Execute the full agent pipeline.

        ``retrieval_query`` is the bare question used for vector search.
        ``query`` (which may include conversation context) is passed to the LLM.
        """
        effective_top_k = top_k or settings.top_k
        embed_q = retrieval_query or query  # use stripped question for embeddings

        with Timer("agent_query") as timer:
            retrieved = retriever.retrieve(
                query=embed_q,
                top_k=effective_top_k,
                metadata_filter=metadata_filter,
            )
            citations = compact_citations(retrieved)

            web_results: list[WebSearchResult] = []
            if web_search_enabled:
                company = (metadata_filter or {}).get("company")
                try:
                    web_results = self._web_search_agent.search(
                        query=embed_q,
                        company=company,
                        max_results=settings.web_search_max_results,
                    )
                except Exception:
                    logger.exception("Web search agent failed; continuing without web results.")

            if web_results:
                result = llm.answer_with_web_context(query, retrieved, citations, web_results, answer_mode=answer_mode)
            else:
                result = llm.answer(query, retrieved, citations, answer_mode=answer_mode)

        web_sources = [
            {"title": r.title, "url": r.url, "snippet": r.snippet}
            for r in web_results
        ]

        return {
            "answer": result["answer"],
            "key_points": result.get("key_points", []),
            "citations": citations,
            "retrieved": retrieved,
            "limitations": result.get("limitations", []),
            "refused": bool(result.get("refused", False)),
            "llm_used": result.get("llm_used", True),
            "latency_ms": timer.result.duration_ms,
            "faithfulness": faithfulness_score(result["answer"], retrieved),
            "relevance": context_relevance_score(embed_q, retrieved),
            "web_sources": web_sources,
        }
