from __future__ import annotations

import json
import logging
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.core.embeddings import EmbeddingClient, QuotaExhaustedError
from app.core.bm25_search import BM25Searcher

logger = logging.getLogger(__name__)


@dataclass
class ChunkRecord:
    id: str
    text: str
    metadata: dict[str, Any]
    source_id: str
    embedding: list[float]


class LocalVectorStore:
    """High-performance local vector store with append-only persistence."""

    def __init__(self, index_path: Path, embedding_client: EmbeddingClient) -> None:
        self.index_path = index_path
        self.embedding_client = embedding_client
        self._records: list[ChunkRecord] = []
        self._id_index: dict[str, int] = {}  # id -> position in _records
        self._company_cache: set[str] = set()
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()
        self._bm25 = BM25Searcher(self._records)

    # ── Loading ────────────────────────────────────────────────

    def _load(self) -> None:
        if not self.index_path.exists():
            self._records = []
            self._id_index = {}
            self._company_cache = set()
            return

        records: list[ChunkRecord] = []
        id_index: dict[str, int] = {}
        companies: set[str] = set()

        with self.index_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                rec = ChunkRecord(**payload)
                pos = id_index.get(rec.id)
                if pos is not None:
                    # Duplicate id — update in place
                    records[pos] = rec
                else:
                    id_index[rec.id] = len(records)
                    records.append(rec)
                company = rec.metadata.get("company")
                if company:
                    companies.add(company)

        self._records = records
        self._id_index = id_index
        self._company_cache = companies
        logger.info("Loaded %d records from %s", len(records), self.index_path)

    # ── Persistence ────────────────────────────────────────────

    def _save_full(self) -> None:
        """Rewrite the entire index file (used after updates to existing records)."""
        with self.index_path.open("w", encoding="utf-8") as handle:
            for record in self._records:
                handle.write(json.dumps(asdict(record), ensure_ascii=True) + "\n")

    def _append_records(self, new_records: list[ChunkRecord]) -> None:
        """Append new records to the index file without rewriting existing data."""
        with self.index_path.open("a", encoding="utf-8") as handle:
            for record in new_records:
                handle.write(json.dumps(asdict(record), ensure_ascii=True) + "\n")

    # ── Upsert ─────────────────────────────────────────────────

    def upsert_text_chunks(self, chunks: list[dict[str, Any]]) -> int:
        """Upsert chunks. If a chunk carries a pre-computed '_embedding' key it is
        used directly, avoiding a redundant API call."""
        if not chunks:
            return 0

        need_embed = [c for c in chunks if "_embedding" not in c]
        if need_embed:
            try:
                computed = self.embedding_client.embed_texts([c["text"] for c in need_embed])
            except QuotaExhaustedError:
                logger.warning("Embedding quota exhausted during ingest — storing chunks for BM25-only retrieval")
                computed = [self.embedding_client._hash_embedding(c["text"]) for c in need_embed]
            for c, emb in zip(need_embed, computed):
                c["_embedding"] = emb

        embeddings = [c["_embedding"] for c in chunks]

        new_records: list[ChunkRecord] = []
        updated_existing = False

        for chunk, embedding in zip(chunks, embeddings):
            rec = ChunkRecord(
                id=chunk["id"],
                text=chunk["text"],
                metadata=chunk.get("metadata", {}),
                source_id=chunk["source_id"],
                embedding=embedding,
            )

            # Track company
            company = rec.metadata.get("company")
            if company:
                self._company_cache.add(company)

            existing_pos = self._id_index.get(rec.id)
            if existing_pos is not None:
                # Update existing record in place
                self._records[existing_pos] = rec
                updated_existing = True
            else:
                # New record
                self._id_index[rec.id] = len(self._records)
                self._records.append(rec)
                new_records.append(rec)

        if updated_existing:
            self._save_full()
            self._bm25 = BM25Searcher(self._records)
        elif new_records:
            self._append_records(new_records)
            self._bm25.add_records(new_records)

        return len(chunks)

    # ── Search ─────────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 6,
        metadata_filter: dict[str, Any] | None = None,
        min_text_length: int = 20,
    ) -> list[dict[str, Any]]:
        if not self._records:
            return []

        try:
            [query_embedding] = self.embedding_client.embed_texts([query])
        except QuotaExhaustedError:
            logger.warning("Embedding quota exhausted — using BM25 fallback for search")
            return self._bm25.search(query, top_k, metadata_filter, min_text_length)

        filtered = [
            r for r in self._records
            if self._matches_filter(r.metadata, metadata_filter)
            and len(r.text.strip()) >= min_text_length  # skip empty / junk chunks
        ]
        if not filtered:
            return []

        scored: list[tuple[float, ChunkRecord]] = []
        for record in filtered:
            score = cosine_similarity(query_embedding, record.embedding)
            scored.append((score, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        results = []
        for score, record in scored[:top_k]:
            results.append(
                {
                    "id": record.id,
                    "text": record.text,
                    "metadata": record.metadata,
                    "source_id": record.source_id,
                    "score": score,
                }
            )
        return results

    # ── Accessors ──────────────────────────────────────────────

    def all_records(self) -> list[ChunkRecord]:
        return list(self._records)

    def list_companies(self) -> list[str]:
        """Return cached set of companies — O(1) instead of scanning all records."""
        return sorted(self._company_cache)

    def record_count(self) -> int:
        return len(self._records)

    @staticmethod
    def _matches_filter(metadata: dict[str, Any], metadata_filter: dict[str, Any] | None) -> bool:
        if not metadata_filter:
            return True

        for key, expected in metadata_filter.items():
            actual = metadata.get(key)
            if isinstance(expected, list):
                if actual not in expected:
                    return False
            else:
                if actual != expected:
                    return False
        return True


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0

    length = min(len(a), len(b))
    dot = sum(a[i] * b[i] for i in range(length))
    norm_a = math.sqrt(sum(x * x for x in a[:length]))
    norm_b = math.sqrt(sum(y * y for y in b[:length]))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
