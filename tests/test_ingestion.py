"""Tests for app.rag.ingestion — JSON document ingestion pipeline."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.config import Settings
from app.core.embeddings import EmbeddingClient
from app.core.vector_store import LocalVectorStore
from app.rag.ingestion import (
    discover_json_documents,
    ingest_all_raw_json,
    ingest_json_documents,
)


class TestIngestJsonDocuments:
    def test_ingests_valid_file(
        self, sample_json_file: Path, vector_store: LocalVectorStore, settings: Settings
    ) -> None:
        stats = ingest_json_documents(sample_json_file, vector_store, settings)
        assert stats["documents"] == 2
        assert stats["chunks"] > 0
        assert len(vector_store.all_records()) > 0

    def test_raises_on_non_array(
        self, tmp_path: Path, vector_store: LocalVectorStore, settings: Settings
    ) -> None:
        bad_file = tmp_path / "bad.json"
        bad_file.write_text('{"not": "an array"}')
        with pytest.raises(ValueError, match="JSON array"):
            ingest_json_documents(bad_file, vector_store, settings)

    def test_skips_items_without_text(
        self, tmp_path: Path, vector_store: LocalVectorStore, settings: Settings
    ) -> None:
        file = tmp_path / "no_text.json"
        file.write_text(json.dumps([{"id": "x"}, {"id": "y", "text": "has text"}]))
        stats = ingest_json_documents(file, vector_store, settings)
        assert stats["documents"] == 1  # only the one with text


class TestDiscoverJsonDocuments:
    def test_finds_json_files(self, tmp_path: Path) -> None:
        (tmp_path / "a.json").write_text("[]")
        (tmp_path / "b.json").write_text("[]")
        (tmp_path / "c.txt").write_text("not json")
        found = discover_json_documents(tmp_path)
        assert len(found) == 2
        assert all(f.suffix == ".json" for f in found)

    def test_empty_directory(self, tmp_path: Path) -> None:
        assert discover_json_documents(tmp_path) == []


class TestIngestAllRawJson:
    def test_ingests_all_raw_files(self, tmp_path: Path) -> None:
        raw_dir = tmp_path / "data" / "raw"
        raw_dir.mkdir(parents=True)
        docs = [
            {"id": "d1", "source_id": "s1", "company": "A", "text": "Some text."},
        ]
        (raw_dir / "docs.json").write_text(json.dumps(docs))

        settings = Settings(google_api_key=None, project_root=tmp_path)
        embedder = EmbeddingClient(settings)
        index_path = tmp_path / "data" / "embeddings" / "index.jsonl"
        store = LocalVectorStore(index_path, embedder)

        summary = ingest_all_raw_json(store, settings)
        assert summary["total_documents"] == 1
        assert summary["total_chunks"] >= 1
