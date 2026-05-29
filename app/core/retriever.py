from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.core.vector_store import LocalVectorStore
from app.rag.temporal import QuarterPeriod, parse_temporal_intent


class RAGRetriever:
    def __init__(self, vector_store: LocalVectorStore) -> None:
        self._vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        intent = parse_temporal_intent(query)
        metadata_filter = metadata_filter or {}

        if intent.periods:
            return self._retrieve_temporal(query, intent.periods, top_k, metadata_filter)

        results = self._vector_store.search(query=query, top_k=top_k, metadata_filter=metadata_filter)
        if results:
            return results
        return self._vector_store.search(query=query, top_k=top_k, metadata_filter=None)

    def _retrieve_temporal(
        self,
        query: str,
        periods: list[QuarterPeriod],
        top_k: int,
        metadata_filter: dict[str, Any],
    ) -> list[dict[str, Any]]:
        each_k = max(1, top_k // max(1, len(periods)))
        combined: list[dict[str, Any]] = []

        for period in periods:
            scoped_filter = dict(metadata_filter)
            scoped_filter["quarter"] = period.quarter
            scoped_filter["year"] = period.year
            hits = self._vector_store.search(query=query, top_k=each_k, metadata_filter=scoped_filter)
            combined.extend(hits)

        if not combined:
            return self._vector_store.search(query=query, top_k=top_k, metadata_filter=metadata_filter)

        deduped = {}
        for item in combined:
            item_id = item["id"]
            if item_id not in deduped or item["score"] > deduped[item_id]["score"]:
                deduped[item_id] = item

        ranked = sorted(deduped.values(), key=lambda record: record["score"], reverse=True)
        return ranked[:top_k]

    def risk_frequency(self, company: str, risk_terms: list[str]) -> list[dict[str, Any]]:
        records = self._vector_store.all_records()
        buckets: dict[tuple[int, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))

        for record in records:
            if str(record.metadata.get("company", "")).lower() != company.lower():
                continue
            year = int(record.metadata.get("year", 0) or 0)
            quarter = str(record.metadata.get("quarter", "NA"))
            text_lower = record.text.lower()
            for term in risk_terms:
                buckets[(year, quarter)][term] += text_lower.count(term.lower())

        output: list[dict[str, Any]] = []
        for (year, quarter), counts in sorted(buckets.items()):
            output.append(
                {
                    "year": year,
                    "quarter": quarter,
                    "counts": dict(counts),
                    "total": sum(counts.values()),
                }
            )
        return output
