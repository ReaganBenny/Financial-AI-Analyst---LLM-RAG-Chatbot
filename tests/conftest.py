"""Shared test fixtures for the Financial RAG Analyst test suite."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import pytest

from app.core.config import Settings
from app.core.embeddings import EmbeddingClient
from app.core.llm import LLMClient
from app.core.retriever import RAGRetriever
from app.core.vector_store import LocalVectorStore


@pytest.fixture()
def tmp_dir(tmp_path: Path) -> Path:
    """Return a temporary directory for test artifacts."""
    return tmp_path


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    """Return a Settings instance pointing at temporary paths."""
    return Settings(
        google_api_key=None,
        project_root=tmp_path,
    )


@pytest.fixture()
def embedding_client(settings: Settings) -> EmbeddingClient:
    """EmbeddingClient using the hash-based fallback (no Google key)."""
    return EmbeddingClient(settings)


@pytest.fixture()
def vector_store(tmp_path: Path, embedding_client: EmbeddingClient) -> LocalVectorStore:
    """LocalVectorStore backed by a temporary JSONL file."""
    index = tmp_path / "test_index.jsonl"
    return LocalVectorStore(index, embedding_client)


@pytest.fixture()
def llm_client(settings: Settings) -> LLMClient:
    """LLMClient without a Google key (exercises fallback path)."""
    return LLMClient(settings)


@pytest.fixture()
def retriever(vector_store: LocalVectorStore) -> RAGRetriever:
    """RAGRetriever using the test vector store."""
    return RAGRetriever(vector_store)


@pytest.fixture()
def sample_chunks() -> list[dict[str, Any]]:
    """A small set of pre-built chunks for testing."""
    return [
        {
            "id": "reliance_q3_fy24:general:0:abc123",
            "text": "Reliance reported consolidated revenue at INR 2.42 trillion in Q3 FY24, "
                    "up from INR 2.10 trillion in Q3 FY23. EBITDA margin improved by 120 bps.",
            "metadata": {
                "company": "Reliance",
                "year": 2024,
                "quarter": "Q3",
                "document_type": "earnings_call",
                "section": "management_commentary",
            },
            "source_id": "Reliance_Q3_FY24_Earnings_Call",
        },
        {
            "id": "reliance_q3_fy23:general:0:def456",
            "text": "Reliance noted mixed demand in export markets and maintained cost discipline. "
                    "Consolidated revenue stood at INR 2.10 trillion while EBITDA margin was 16.8%.",
            "metadata": {
                "company": "Reliance",
                "year": 2023,
                "quarter": "Q3",
                "document_type": "earnings_call",
                "section": "management_commentary",
            },
            "source_id": "Reliance_Q3_FY23_Earnings_Call",
        },
        {
            "id": "tcs_q3_fy24:general:0:ghi789",
            "text": "TCS reported stable demand in BFSI and healthcare verticals. "
                    "Revenue grew to INR 610 billion, with operating margin at 24.5%. "
                    "Management emphasized data privacy and regulatory compliance.",
            "metadata": {
                "company": "TCS",
                "year": 2024,
                "quarter": "Q3",
                "document_type": "earnings_call",
                "section": "ceo_remarks",
            },
            "source_id": "TCS_Q3_FY24_Earnings_Call",
        },
        {
            "id": "tcs_q2_fy24:general:0:jkl012",
            "text": "TCS delivered revenue of INR 598 billion with operating margin at 24.1%. "
                    "Key risk mentions included data privacy obligations and client concentration in banking.",
            "metadata": {
                "company": "TCS",
                "year": 2024,
                "quarter": "Q2",
                "document_type": "earnings_call",
                "section": "risk_factors",
            },
            "source_id": "TCS_Q2_FY24_Earnings_Call",
        },
    ]


@pytest.fixture()
def seeded_vector_store(
    vector_store: LocalVectorStore, sample_chunks: list[dict[str, Any]]
) -> LocalVectorStore:
    """Vector store pre-loaded with sample chunks."""
    vector_store.upsert_text_chunks(sample_chunks)
    return vector_store


@pytest.fixture()
def seeded_retriever(seeded_vector_store: LocalVectorStore) -> RAGRetriever:
    """Retriever backed by a pre-seeded vector store."""
    return RAGRetriever(seeded_vector_store)


@pytest.fixture()
def sample_json_file(tmp_path: Path) -> Path:
    """Write a small sample JSON file and return the path."""
    docs = [
        {
            "id": "test_doc_1",
            "source_id": "Test_Doc_1",
            "company": "Acme",
            "year": 2024,
            "quarter": "Q1",
            "document_type": "earnings_call",
            "text": "# Summary\nAcme reported revenue of $1 billion in Q1 2024.\n\n# Risk Factors\nSupply chain and regulatory risks remain.",
        },
        {
            "id": "test_doc_2",
            "source_id": "Test_Doc_2",
            "company": "Acme",
            "year": 2024,
            "quarter": "Q2",
            "document_type": "earnings_call",
            "text": "Acme revenue reached $1.1 billion in Q2 2024.",
        },
    ]
    path = tmp_path / "data" / "raw" / "test_docs.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(docs), encoding="utf-8")
    return path
