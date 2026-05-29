"""Tests for the FastAPI endpoints — health, ingest, and query."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.embeddings import EmbeddingClient
from app.core.llm import LLMClient
from app.core.retriever import RAGRetriever
from app.core.vector_store import LocalVectorStore
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    """Create a FastAPI test client with all state wired to temporary paths."""
    settings = Settings(google_api_key=None, project_root=tmp_path)

    # Seed raw data for ingest tests
    raw_dir = settings.raw_data_dir
    raw_dir.mkdir(parents=True, exist_ok=True)
    docs = [
        {
            "id": "test_1",
            "source_id": "Test_1",
            "company": "Acme",
            "year": 2024,
            "quarter": "Q1",
            "document_type": "earnings_call",
            "text": "Acme reported revenue of $1 billion in Q1 2024. Regulatory and supply chain risks remain. Regulatory compliance is a priority.",
        },
    ]
    (raw_dir / "test.json").write_text(json.dumps(docs))

    app = create_app()

    # Override app state with test instances
    embedding_client = EmbeddingClient(settings)
    vector_store = LocalVectorStore(settings.index_path, embedding_client)
    retriever = RAGRetriever(vector_store)
    llm = LLMClient(settings)

    app.state.settings = settings
    app.state.embedding_client = embedding_client
    app.state.vector_store = vector_store
    app.state.retriever = retriever
    app.state.llm = llm

    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self, client: TestClient) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestIngestEndpoint:
    def test_ingest_all(self, client: TestClient) -> None:
        resp = client.post("/api/ingest", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["details"]["total_documents"] >= 1

    def test_ingest_specific_file(self, client: TestClient) -> None:
        resp = client.post("/api/ingest", json={"json_file": "test.json"})
        assert resp.status_code == 200
        assert resp.json()["details"]["documents"] >= 1

    def test_ingest_missing_file(self, client: TestClient) -> None:
        resp = client.post("/api/ingest", json={"json_file": "nonexistent.json"})
        assert resp.status_code == 404


class TestQueryEndpoint:
    def test_query_empty_store(self, client: TestClient) -> None:
        resp = client.post(
            "/api/query", json={"query": "What is the revenue?"}
        )
        assert resp.status_code == 200
        data = resp.json()
        # Should succeed with a "not enough context" type answer
        assert "answer" in data

    def test_query_after_ingest(self, client: TestClient) -> None:
        client.post("/api/ingest", json={})
        resp = client.post(
            "/api/query",
            json={"query": "What was Acme revenue in Q1 2024?", "filters": {"company": "Acme"}},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert data["latency_ms"] >= 0
        assert isinstance(data["faithfulness"], float)
        assert isinstance(data["relevance"], float)

    def test_query_guardrail_blocks_advice(self, client: TestClient) -> None:
        resp = client.post(
            "/api/query", json={"query": "Should I buy Acme stock now?"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["refused"] is True

    def test_query_validation_rejects_short_query(self, client: TestClient) -> None:
        resp = client.post("/api/query", json={"query": "ab"})
        assert resp.status_code == 422  # Pydantic validation error


class TestRiskTrendsEndpoint:
    def test_risk_trends_empty(self, client: TestClient) -> None:
        resp = client.get("/api/query/risk-trends", params={"company": "Acme"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["company"] == "Acme"
        assert "timeline" in data

    def test_risk_trends_after_ingest(self, client: TestClient) -> None:
        client.post("/api/ingest", json={})
        resp = client.get("/api/query/risk-trends", params={"company": "Acme"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["timeline"]) > 0
