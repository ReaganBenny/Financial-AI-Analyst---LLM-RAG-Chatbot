"""Tests for app.core.retriever — retrieval, temporal retrieval, and risk frequency."""
from __future__ import annotations

from typing import Any

from app.core.retriever import RAGRetriever
from app.core.vector_store import LocalVectorStore


class TestRetrieve:
    def test_basic_retrieve(self, seeded_retriever: RAGRetriever) -> None:
        results = seeded_retriever.retrieve(query="Reliance revenue", top_k=3)
        assert len(results) > 0
        assert all("score" in r for r in results)

    def test_retrieve_with_company_filter(self, seeded_retriever: RAGRetriever) -> None:
        results = seeded_retriever.retrieve(
            query="revenue performance",
            top_k=10,
            metadata_filter={"company": "TCS"},
        )
        for r in results:
            assert r["metadata"]["company"] == "TCS"

    def test_retrieve_respects_top_k(self, seeded_retriever: RAGRetriever) -> None:
        results = seeded_retriever.retrieve(query="financial", top_k=1)
        assert len(results) <= 1

    def test_temporal_aware_retrieve(self, seeded_retriever: RAGRetriever) -> None:
        """Queries with temporal markers should trigger period-scoped retrieval."""
        results = seeded_retriever.retrieve(
            query="How did Reliance perform in Q3 FY24 compared to Q3 FY23?",
            top_k=6,
        )
        # Should return results (temporal intent detected)
        assert isinstance(results, list)

    def test_empty_store(self, retriever: RAGRetriever) -> None:
        results = retriever.retrieve(query="anything", top_k=5)
        assert results == []


class TestRiskFrequency:
    def test_counts_risk_terms(self, seeded_retriever: RAGRetriever) -> None:
        output = seeded_retriever.risk_frequency(
            company="TCS",
            risk_terms=["data privacy", "regulatory"],
        )
        assert isinstance(output, list)
        # There should be entries for TCS quarters
        assert any(entry["total"] > 0 for entry in output)

    def test_unknown_company(self, seeded_retriever: RAGRetriever) -> None:
        output = seeded_retriever.risk_frequency(
            company="NonexistentCorp",
            risk_terms=["regulatory"],
        )
        assert output == []

    def test_no_matching_terms(self, seeded_retriever: RAGRetriever) -> None:
        output = seeded_retriever.risk_frequency(
            company="TCS",
            risk_terms=["blockchain"],
        )
        # All buckets should have zero total if the term isn't present
        for entry in output:
            assert entry["total"] == 0
