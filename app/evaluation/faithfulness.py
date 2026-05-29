from __future__ import annotations

import re
from typing import Any


def faithfulness_score(answer: str, retrieved_chunks: list[dict[str, Any]]) -> float:
    if not answer.strip() or not retrieved_chunks:
        return 0.0

    context = " ".join(chunk["text"].lower() for chunk in retrieved_chunks)
    claims = [segment.strip() for segment in re.split(r"[.!?]\s+", answer) if segment.strip()]
    if not claims:
        return 0.0

    supported = 0
    for claim in claims:
        tokens = [t for t in re.findall(r"[a-z0-9]+", claim.lower()) if len(t) > 3]
        if not tokens:
            continue
        overlap = sum(1 for token in tokens if token in context)
        if overlap / max(1, len(tokens)) >= 0.45:
            supported += 1

    return round(supported / max(1, len(claims)), 3)
