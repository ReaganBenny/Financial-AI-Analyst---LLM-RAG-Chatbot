from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings
from app.core.embeddings import EmbeddingClient
from app.core.vector_store import LocalVectorStore
from app.rag.ingestion import ingest_json_documents


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a specific transcript/report JSON file")
    parser.add_argument("json_file", help="Path to JSON file (absolute or relative to data/raw)")
    args = parser.parse_args()

    settings = get_settings()
    input_path = Path(args.json_file)
    if not input_path.is_absolute():
        input_path = settings.raw_data_dir / args.json_file

    embedder = EmbeddingClient(settings)
    store = LocalVectorStore(settings.index_path, embedder)
    result = ingest_json_documents(input_path, store, settings)
    print({"file": str(input_path), **result})
