from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.health import router as health_router
from app.api.ingest import router as ingest_router
from app.api.query import router as query_router
from app.core.config import get_settings
from app.core.embeddings import EmbeddingClient
from app.core.llm import LLMClient
from app.core.retriever import RAGRetriever
from app.middleware.auth import APIKeyMiddleware


def _build_vector_store(settings, embedding_client):
    """Return FAISSVectorStore when VECTOR_STORE=faiss (default), else LocalVectorStore."""
    store_type = settings.app_env  # reuse settings object but read env var directly
    import os
    if os.getenv("VECTOR_STORE", "faiss").lower() == "faiss":
        try:
            from app.core.faiss_store import FAISSVectorStore
            return FAISSVectorStore(settings.index_path, embedding_client)
        except ImportError:
            import logging
            logging.getLogger(__name__).warning("faiss-cpu not installed; falling back to LocalVectorStore")
    from app.core.vector_store import LocalVectorStore
    return LocalVectorStore(settings.index_path, embedding_client)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Source-grounded financial RAG chatbot with temporal-aware retrieval.",
    )

    app.add_middleware(APIKeyMiddleware)

    embedding_client = EmbeddingClient(settings, fallback_dimensions=256)
    vector_store = _build_vector_store(settings, embedding_client)
    retriever = RAGRetriever(vector_store)
    llm = LLMClient(settings)

    app.state.settings = settings
    app.state.embedding_client = embedding_client
    app.state.vector_store = vector_store
    app.state.retriever = retriever
    app.state.llm = llm

    app.include_router(health_router)
    app.include_router(ingest_router)
    app.include_router(query_router)

    images_dir = settings.images_dir
    images_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static/images", StaticFiles(directory=str(images_dir)), name="images")

    return app


app = create_app()
