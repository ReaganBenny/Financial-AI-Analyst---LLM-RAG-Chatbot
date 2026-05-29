"""Tests for app.core.vector_store — local JSONL vector store with cosine similarity search."""
from __future__ import annotations

from typing import Any

import pytest

from app.core.vector_store import LocalVectorStore, cosine_similarity


class TestCoseSimilarity:
    def test_identical_vectors(self) -> None:
        a = [1.0, 0.0, 0.0]
        assert abs(cosine_similarity(a, a) - 1.0) < 1e-6

    def test_orthogonal_vectors(self) -> None:
        a = [1.0, 0.0]
        b = [0.0, 1.0]
        assert abs(cosine_similarity(a, b)) < 1e-6

    def test_opposite_vectors(self) -> None:
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert abs(cosine_similarity(a, b) + 1.0) < 1e-6

    def test_empty_vectors(self) -> None:
        assert cosine_similarity([], []) == 0.0

    def test_zero_vector(self) -> None:
        assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0


class TestLocalVectorStore:
    def test_upsert_and_search(
        self, vector_store: LocalVectorStore, sample_chunks: list[dict[str, Any]]
    ) -> None:
        count = vector_store.upsert_text_chunks(sample_chunks)
        assert count == len(sample_chunks)

        results = vector_store.search(query="Reliance revenue Q3", top_k=2)
        assert len(results) <= 2
        assert all("score" in r for r in results)

    def test_upsert_empty_list(self, vector_store: LocalVectorStore) -> None:
        assert vector_store.upsert_text_chunks([]) == 0

    def test_metadata_filter(
        self, seeded_vector_store: LocalVectorStore
    ) -> None:
        results = seeded_vector_store.search(
            query="revenue", top_k=10, metadata_filter={"company": "TCS"}
        )
        for r in results:
            assert r["metadata"]["company"] == "TCS"

    def test_metadata_filter_no_match(
        self, seeded_vector_store: LocalVectorStore
    ) -> None:
        results = seeded_vector_store.search(
            query="revenue", top_k=10, metadata_filter={"company": "Nonexistent"}
        )
        assert results == []

    def test_search_empty_store(self, vector_store: LocalVectorStore) -> None:
        results = vector_store.search("anything")
        assert results == []

    def test_upsert_deduplicates_by_id(
        self, vector_store: LocalVectorStore
    ) -> None:
        chunk = {
            "id": "dup_1",
            "text": "Original text.",
            "metadata": {},
            "source_id": "src",
        }
        vector_store.upsert_text_chunks([chunk])
        updated = {**chunk, "text": "Updated text."}
        vector_store.upsert_text_chunks([updated])
        records = vector_store.all_records()
        matching = [r for r in records if r.id == "dup_1"]
        assert len(matching) == 1
        assert matching[0].text == "Updated text."

    def test_persistence_across_reload(
        self, tmp_path, embedding_client, sample_chunks: list[dict[str, Any]]
    ) -> None:
        index = tmp_path / "persist_test.jsonl"
        store1 = LocalVectorStore(index, embedding_client)
        store1.upsert_text_chunks(sample_chunks)

        store2 = LocalVectorStore(index, embedding_client)
        assert len(store2.all_records()) == len(sample_chunks)

    def test_all_records(
        self, seeded_vector_store: LocalVectorStore, sample_chunks: list[dict[str, Any]]
    ) -> None:
        records = seeded_vector_store.all_records()
        assert len(records) == len(sample_chunks)

    def test_matches_filter_with_list_value(self) -> None:
        assert LocalVectorStore._matches_filter(
            {"quarter": "Q3"}, {"quarter": ["Q2", "Q3"]}
        )
        assert not LocalVectorStore._matches_filter(
            {"quarter": "Q1"}, {"quarter": ["Q2", "Q3"]}
        )
