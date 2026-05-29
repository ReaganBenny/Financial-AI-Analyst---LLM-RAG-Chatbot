from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.vector_store import LocalVectorStore
from app.rag.chunker import create_chunks

logger = logging.getLogger(__name__)


def ingest_json_documents(
    json_path: Path,
    vector_store: LocalVectorStore,
    settings: Settings,
) -> dict[str, int]:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Expected a JSON array of documents.")

    total_docs = 0
    all_chunks: list[dict[str, Any]] = []

    for item in payload:
        if not isinstance(item, dict) or "text" not in item:
            continue

        document_id = str(item.get("id") or f"doc_{total_docs + 1}")
        source_id = str(item.get("source_id") or document_id)
        text = str(item["text"])

        metadata = {
            "company": item.get("company", "Unknown"),
            "year": int(item.get("year", 0) or 0),
            "quarter": item.get("quarter", "NA"),
            "document_type": item.get("document_type", "document"),
            "section": item.get("section", "general"),
        }

        chunks = create_chunks(
            document_id=document_id,
            text=text,
            base_metadata=metadata,
            source_id=source_id,
            max_chunk_chars=settings.max_chunk_chars,
            overlap_chars=settings.chunk_overlap_chars,
        )
        all_chunks.extend(chunks)
        total_docs += 1

    # Single batched upsert — one embedding call + one file write
    total_chunks = vector_store.upsert_text_chunks(all_chunks) if all_chunks else 0
    logger.info("Ingested %d documents → %d chunks from %s", total_docs, total_chunks, json_path)

    return {"documents": total_docs, "chunks": total_chunks}


def discover_json_documents(raw_data_dir: Path) -> list[Path]:
    return sorted(raw_data_dir.glob("*.json"))


def ingest_all_raw_json(vector_store: LocalVectorStore, settings: Settings) -> dict[str, Any]:
    files = discover_json_documents(settings.raw_data_dir)
    summary: dict[str, Any] = {"files": [], "total_documents": 0, "total_chunks": 0}

    for file_path in files:
        stats = ingest_json_documents(file_path, vector_store, settings)
        summary["files"].append({"file": str(file_path), **stats})
        summary["total_documents"] += stats["documents"]
        summary["total_chunks"] += stats["chunks"]

    return summary
