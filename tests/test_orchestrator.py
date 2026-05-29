"""Tests for the agent orchestrator."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.agents.orchestrator import AgentOrchestrator
from app.agents.web_search import WebSearchResult


@pytest.fixture()
def mock_retriever() -> MagicMock:
    retriever = MagicMock()
    retriever.retrieve.return_value = [
        {
            "source_id": "Test_Doc_1",
            "text": "Acme reported revenue of $1 billion in Q1 2024.",
            "score": 0.95,
            "metadata": {"company": "Acme", "year": 2024, "quarter": "Q1"},
        }
    ]
    return retriever


@pytest.fixture()
def mock_llm() -> MagicMock:
    llm = MagicMock()
    llm.answer.return_value = {
        "answer": "Acme revenue was $1 billion.",
        "key_points": ["Revenue of $1 billion"],
        "citation_ids": ["Test_Doc_1"],
        "limitations": [],
        "refused": False,
    }
    llm.answer_with_web_context.return_value = {
        "answer": "Acme revenue was $1 billion. Web sources confirm growth.",
        "key_points": ["Revenue of $1 billion", "Growth confirmed by multiple sources"],
        "citation_ids": ["Test_Doc_1"],
        "web_sources_used": ["https://example.com"],
        "limitations": [],
        "refused": False,
    }
    return llm


@pytest.fixture()
def mock_settings() -> MagicMock:
    settings = MagicMock()
    settings.top_k = 6
    settings.web_search_enabled = True
    settings.web_search_max_results = 5
    return settings


class TestOrchestratorWithWebSearch:
    def test_runs_web_search_when_enabled(
        self, mock_retriever: MagicMock, mock_llm: MagicMock, mock_settings: MagicMock
    ) -> None:
        web_results = [
            WebSearchResult(
                title="Acme Q1 Results", url="https://example.com", snippet="Revenue grew.", source="example.com"
            )
        ]
        mock_agent = MagicMock()
        mock_agent.search.return_value = web_results

        orchestrator = AgentOrchestrator(web_search_agent=mock_agent)
        result = orchestrator.run(
            query="How did Acme perform in Q1 2024?",
            retriever=mock_retriever,
            llm=mock_llm,
            settings=mock_settings,
            web_search_enabled=True,
        )

        assert "answer" in result
        assert len(result["web_sources"]) == 1
        assert result["web_sources"][0]["url"] == "https://example.com"
        mock_llm.answer_with_web_context.assert_called_once()
        mock_agent.search.assert_called_once()


class TestOrchestratorWithoutWebSearch:
    def test_skips_web_search_when_disabled(
        self, mock_retriever: MagicMock, mock_llm: MagicMock, mock_settings: MagicMock
    ) -> None:
        mock_agent = MagicMock()
        orchestrator = AgentOrchestrator(web_search_agent=mock_agent)
        result = orchestrator.run(
            query="How did Acme perform in Q1 2024?",
            retriever=mock_retriever,
            llm=mock_llm,
            settings=mock_settings,
            web_search_enabled=False,
        )

        assert "answer" in result
        assert result["web_sources"] == []
        mock_llm.answer.assert_called_once()
        mock_agent.search.assert_not_called()


class TestOrchestratorWebSearchFailure:
    def test_graceful_fallback_on_search_failure(
        self, mock_retriever: MagicMock, mock_llm: MagicMock, mock_settings: MagicMock
    ) -> None:
        mock_agent = MagicMock()
        mock_agent.search.side_effect = RuntimeError("Network error")

        orchestrator = AgentOrchestrator(web_search_agent=mock_agent)
        result = orchestrator.run(
            query="How did Acme perform in Q1 2024?",
            retriever=mock_retriever,
            llm=mock_llm,
            settings=mock_settings,
            web_search_enabled=True,
        )

        # Should fall back to RAG-only
        assert "answer" in result
        assert result["web_sources"] == []
        mock_llm.answer.assert_called_once()
