"""Tests for app.core.embeddings — hash-based fallback embedding client."""
from __future__ import annotations

import math

from app.core.embeddings import EmbeddingClient
from app.core.config import Settings


def _make_client(dimensions: int = 768) -> EmbeddingClient:
    settings = Settings(google_api_key=None)
    return EmbeddingClient(settings, fallback_dimensions=dimensions)


class TestEmbeddingClient:
    def test_embed_texts_returns_correct_count(self) -> None:
        client = _make_client()
        results = client.embed_texts(["hello world", "another text"])
        assert len(results) == 2

    def test_embedding_dimension(self) -> None:
        client = _make_client(dimensions=768)
        [embedding] = client.embed_texts(["test"])
        assert len(embedding) == 768

    def test_embedding_is_normalised(self) -> None:
        client = _make_client()
        [embedding] = client.embed_texts(["normalisation check"])
        norm = math.sqrt(sum(v * v for v in embedding))
        assert abs(norm - 1.0) < 1e-6

    def test_deterministic(self) -> None:
        client = _make_client()
        [e1] = client.embed_texts(["same input"])
        [e2] = client.embed_texts(["same input"])
        assert e1 == e2

    def test_different_texts_produce_different_embeddings(self) -> None:
        client = _make_client()
        [e1] = client.embed_texts(["apple"])
        [e2] = client.embed_texts(["banana"])
        assert e1 != e2

    def test_empty_list(self) -> None:
        client = _make_client()
        assert client.embed_texts([]) == []

    def test_empty_text_returns_zero_vector(self) -> None:
        client = _make_client(dimensions=768)
        [embedding] = client.embed_texts([""])
        assert all(v == 0.0 for v in embedding)
