from __future__ import annotations

import re
from typing import Any


def context_relevance_score(query: str, retrieved_chunks: list[dict[str, Any]]) -> float:
    query_terms = set(t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2)
    if not query_terms or not retrieved_chunks:
        return 0.0

    overlap_scores = []
    for chunk in retrieved_chunks:
        text_terms = set(t for t in re.findall(r"[a-z0-9]+", chunk["text"].lower()) if len(t) > 2)
        overlap = len(query_terms & text_terms) / max(1, len(query_terms))
        overlap_scores.append(overlap)

    return round(sum(overlap_scores) / len(overlap_scores), 3)
