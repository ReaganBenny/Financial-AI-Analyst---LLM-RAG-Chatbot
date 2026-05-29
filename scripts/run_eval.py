from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings
from app.core.embeddings import EmbeddingClient
from app.core.llm import LLMClient
from app.core.retriever import RAGRetriever
from app.core.vector_store import LocalVectorStore
from app.evaluation.faithfulness import faithfulness_score
from app.evaluation.relevance import context_relevance_score
from app.rag.citation import compact_citations


EVAL_QUERIES = [
    "How did Reliance perform in Q3 FY24 vs Q3 FY23?",
    "What risks has TCS emphasized repeatedly across FY24?",
    "Summarize margin movement in Reliance Q3 results.",
]


if __name__ == "__main__":
    settings = get_settings()
    embedder = EmbeddingClient(settings)
    store = LocalVectorStore(settings.index_path, embedder)
    retriever = RAGRetriever(store)
    llm = LLMClient(settings)

    rows = []
    for query in EVAL_QUERIES:
        retrieved = retriever.retrieve(query=query, top_k=settings.top_k, metadata_filter={})
        citations = compact_citations(retrieved)
        result = llm.answer(query, retrieved, citations)
        rows.append(
            {
                "query": query,
                "faithfulness": faithfulness_score(result["answer"], retrieved),
                "relevance": context_relevance_score(query, retrieved),
                "citations": len(citations),
                "refused": result.get("refused", False),
            }
        )

    print(json.dumps(rows, indent=2))
