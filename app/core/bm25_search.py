from __future__ import annotations

import logging
import re
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.vector_store import ChunkRecord

logger = logging.getLogger(__name__)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Searcher:
    """BM25 keyword search over stored chunks — zero API calls.

    Built once at vector-store startup from all loaded records.
    Used automatically when the embedding API is unavailable (quota exhausted).
    """

    def __init__(self, records: list["ChunkRecord"]) -> None:
        from rank_bm25 import BM25Okapi

        self._records = list(records)
        corpus = [_tokenize(r.text) for r in self._records]
        self._bm25 = BM25Okapi(corpus) if corpus else None
        logger.info("BM25 index built: %d records", len(self._records))

    def add_records(self, new_records: list["ChunkRecord"]) -> None:
        """Extend the BM25 index with newly upserted records."""
        if not new_records:
            return
        from rank_bm25 import BM25Okapi

        self._records.extend(new_records)
        corpus = [_tokenize(r.text) for r in self._records]
        self._bm25 = BM25Okapi(corpus)

    def search(
        self,
        query: str,
        top_k: int = 6,
        metadata_filter: dict[str, Any] | None = None,
        min_text_length: int = 20,
    ) -> list[dict[str, Any]]:
        if self._bm25 is None or not self._records:
            return []

        tokens = _tokenize(query)
        if not tokens:
            return []

        raw_scores = self._bm25.get_scores(tokens)
        max_score = max(raw_scores) if raw_scores.any() else 1.0
        if max_score == 0:
            max_score = 1.0

        # Collect scored candidates, apply filters
        scored: list[tuple[float, "ChunkRecord"]] = []
        for score, rec in zip(raw_scores, self._records):
            if len(rec.text.strip()) < min_text_length:
                continue
            if metadata_filter and not _matches_filter(rec.metadata, metadata_filter):
                continue
            scored.append((float(score) / max_score, rec))

        scored.sort(key=lambda x: x[0], reverse=True)

        return [
            {
                "id": rec.id,
                "text": rec.text,
                "metadata": rec.metadata,
                "source_id": rec.source_id,
                "score": score,
            }
            for score, rec in scored[:top_k]
            if score > 0
        ]


def _matches_filter(metadata: dict[str, Any], metadata_filter: dict[str, Any]) -> bool:
    for key, expected in metadata_filter.items():
        actual = metadata.get(key)
        if isinstance(expected, list):
            if actual not in expected:
                return False
        elif actual != expected:
            return False
    return True
