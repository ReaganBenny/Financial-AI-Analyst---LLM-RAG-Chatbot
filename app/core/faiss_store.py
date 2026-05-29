from __future__ import annotations

import json
import logging
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from app.core.embeddings import EmbeddingClient, QuotaExhaustedError
from app.core.bm25_search import BM25Searcher
from app.core.vector_store import ChunkRecord

logger = logging.getLogger(__name__)


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return vec
    return [x / norm for x in vec]


class FAISSVectorStore:
    """FAISS-backed vector store with JSONL persistence.

    The FAISS index lives in RAM and is rebuilt from index.jsonl on startup
    (rebuild of 11k × 256-dim vectors takes <1 s). New upserts are appended
    to JSONL and added to the live FAISS index; updates trigger a full rebuild.
    """

    def __init__(self, index_path: Path, embedding_client: EmbeddingClient) -> None:
        import faiss  # imported lazily so the rest of the app boots without faiss

        self.index_path = index_path
        self.embedding_client = embedding_client
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        self._records: list[ChunkRecord] = []
        self._id_index: dict[str, int] = {}
        self._company_cache: set[str] = set()
        self._faiss = faiss  # keep module reference
        self._index: Any = None  # faiss index, built after load
        self._dim: int = 0

        self._load()
        self._bm25 = BM25Searcher(self._records)

    # ── Loading & FAISS build ──────────────────────────────────────────────────

    def _load(self) -> None:
        records: list[ChunkRecord] = []
        id_index: dict[str, int] = {}
        companies: set[str] = set()

        if self.index_path.exists():
            with self.index_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    payload = json.loads(line)
                    rec = ChunkRecord(**payload)
                    pos = id_index.get(rec.id)
                    if pos is not None:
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
        self._rebuild_faiss_index()

    def _rebuild_faiss_index(self) -> None:
        if not self._records:
            self._index = None
            self._dim = 0
            return

        # Use the most common embedding dimension (handles mixed-dim JSONL from model migrations)
        from collections import Counter
        dim_counts = Counter(len(r.embedding) for r in self._records)
        dim = dim_counts.most_common(1)[0][0]
        self._dim = dim

        eligible = [r for r in self._records if len(r.embedding) == dim]
        skipped = len(self._records) - len(eligible)
        if skipped:
            logger.warning("Skipped %d records with wrong embedding dimension (expected %d)", skipped, dim)

        index = self._faiss.IndexFlatIP(dim)
        vecs = np.array([_normalize(r.embedding) for r in eligible], dtype=np.float32)
        index.add(vecs)  # type: ignore[arg-type]
        self._index = index
        # Keep a positional map: FAISS index position → self._records index
        self._faiss_pos_to_record: list[int] = [self._id_index[r.id] for r in eligible]
        logger.info("FAISS index built: %d vectors × %d dims (%d skipped)", len(eligible), dim, skipped)

    # ── Persistence ────────────────────────────────────────────────────────────

    def _save_full(self) -> None:
        with self.index_path.open("w", encoding="utf-8") as fh:
            for rec in self._records:
                fh.write(json.dumps(asdict(rec), ensure_ascii=True) + "\n")

    def _append_records(self, new_records: list[ChunkRecord]) -> None:
        with self.index_path.open("a", encoding="utf-8") as fh:
            for rec in new_records:
                fh.write(json.dumps(asdict(rec), ensure_ascii=True) + "\n")

    # ── Upsert ─────────────────────────────────────────────────────────────────

    def upsert_text_chunks(self, chunks: list[dict[str, Any]]) -> int:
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
            company = rec.metadata.get("company")
            if company:
                self._company_cache.add(company)

            existing_pos = self._id_index.get(rec.id)
            if existing_pos is not None:
                self._records[existing_pos] = rec
                updated_existing = True
            else:
                self._id_index[rec.id] = len(self._records)
                self._records.append(rec)
                new_records.append(rec)

        if updated_existing:
            self._save_full()
            self._rebuild_faiss_index()
            self._bm25 = BM25Searcher(self._records)
        elif new_records:
            self._append_records(new_records)
            if self._index is None:
                self._rebuild_faiss_index()
            else:
                eligible = [r for r in new_records if len(r.embedding) == self._dim]
                if eligible:
                    vecs = np.array([_normalize(r.embedding) for r in eligible], dtype=np.float32)
                    self._index.add(vecs)  # type: ignore[arg-type]
                    pos_map = getattr(self, "_faiss_pos_to_record", [])
                    pos_map.extend(self._id_index[r.id] for r in eligible)
                    self._faiss_pos_to_record = pos_map
            self._bm25.add_records(new_records)

        return len(chunks)

    # ── Search ─────────────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 6,
        metadata_filter: dict[str, Any] | None = None,
        min_text_length: int = 20,
    ) -> list[dict[str, Any]]:
        if not self._records or self._index is None:
            return []

        try:
            [q_emb] = self.embedding_client.embed_texts([query])
        except QuotaExhaustedError:
            logger.warning("Embedding quota exhausted — using BM25 fallback for search")
            return self._bm25.search(query, top_k, metadata_filter, min_text_length)

        q_vec = np.array([_normalize(q_emb)], dtype=np.float32)

        fetch_k = min(max(top_k * 6, 40), len(self._records))
        distances, indices = self._index.search(q_vec, fetch_k)  # type: ignore[arg-type]

        pos_map = getattr(self, "_faiss_pos_to_record", None)
        results: list[dict[str, Any]] = []
        for score, idx in zip(distances[0], indices[0]):
            if idx < 0:
                continue
            rec_idx = pos_map[idx] if pos_map is not None else idx
            rec = self._records[rec_idx]
            if len(rec.text.strip()) < min_text_length:
                continue
            if not self._matches_filter(rec.metadata, metadata_filter):
                continue
            results.append({
                "id": rec.id,
                "text": rec.text,
                "metadata": rec.metadata,
                "source_id": rec.source_id,
                "score": float(score),
            })
            if len(results) >= top_k:
                break

        return results

    # ── Accessors ──────────────────────────────────────────────────────────────

    def all_records(self) -> list[ChunkRecord]:
        return list(self._records)

    def list_companies(self) -> list[str]:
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
            elif actual != expected:
                return False
        return True
