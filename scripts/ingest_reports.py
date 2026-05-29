from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings
from app.core.embeddings import EmbeddingClient
from app.core.vector_store import LocalVectorStore
from app.rag.ingestion import ingest_all_raw_json


if __name__ == "__main__":
    settings = get_settings()
    embedder = EmbeddingClient(settings)
    store = LocalVectorStore(settings.index_path, embedder)
    summary = ingest_all_raw_json(store, settings)
    print(summary)
