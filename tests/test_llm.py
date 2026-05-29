"""Tests for app.core.llm — LLM client guardrails and fallback behaviour."""
from __future__ import annotations

from app.core.config import Settings
from app.core.llm import LLMClient


def _make_client(strict: bool = True) -> LLMClient:
    settings = Settings(google_api_key=None, strict_guardrails=strict)
    return LLMClient(settings)


class TestGuardrails:
    def test_blocks_buy_query(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("Should I buy Reliance stock?")

    def test_blocks_sell_query(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("When should I sell my shares?")

    def test_blocks_target_price(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("What is the target price for TCS?")

    def test_blocks_invest_query(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("Should I invest in this company?")

    def test_blocks_prediction_query(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("Give me a stock price prediction for next month.")

    def test_blocks_multibagger(self) -> None:
        client = _make_client()
        assert client.is_prohibited_query("Is this stock a multibagger?")

    def test_allows_research_query(self) -> None:
        client = _make_client()
        assert not client.is_prohibited_query("What risks did TCS emphasise in Q3 FY24?")

    def test_allows_performance_query(self) -> None:
        client = _make_client()
        assert not client.is_prohibited_query("How did Reliance perform in Q3 FY24?")


class TestAnswer:
    def test_refused_when_guardrail_triggers(self) -> None:
        client = _make_client(strict=True)
        result = client.answer("Should I buy this stock?", [], [])
        assert result["refused"] is True
        assert "cannot provide" in result["answer"].lower() or "cannot" in result["answer"].lower()

    def test_returns_no_context_message_when_no_chunks(self) -> None:
        client = _make_client()
        result = client.answer("What happened?", [], [])
        assert "enough" in result["answer"].lower() or "source" in result["answer"].lower()
        assert result["refused"] is False

    def test_fallback_answer_with_chunks(self) -> None:
        client = _make_client()
        chunks = [
            {
                "text": "Reliance consolidated revenue was INR 2.42 trillion.",
                "source_id": "SRC_1",
            },
            {
                "text": "EBITDA margin improved by 120 bps.",
                "source_id": "SRC_2",
            },
        ]
        citations = [
            {"source_id": "SRC_1", "label": "Reliance Q3 FY24"},
            {"source_id": "SRC_2", "label": "Reliance Q3 FY24"},
        ]
        result = client.answer("Revenue performance?", chunks, citations)
        assert result["refused"] is False
        assert len(result["key_points"]) > 0
        assert len(result["citation_ids"]) > 0
        assert "fallback" in result["limitations"][0].lower() or "llm" in result["limitations"][0].lower()

    def test_guardrail_off_allows_prohibited_query(self) -> None:
        client = _make_client(strict=False)
        chunks = [{"text": "Buy signal detected.", "source_id": "s1"}]
        citations = [{"source_id": "s1", "label": "test"}]
        result = client.answer("Should I buy this?", chunks, citations)
        # When guardrails are off, the query should not be refused
        assert result["refused"] is False
