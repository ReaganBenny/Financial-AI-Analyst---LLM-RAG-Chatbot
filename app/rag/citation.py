from __future__ import annotations

from typing import Any


def citation_label(source_id: str, metadata: dict[str, Any]) -> str:
    company = metadata.get("company", "Unknown")
    quarter = metadata.get("quarter", "NA")
    year = metadata.get("year", "NA")
    doc_type = metadata.get("document_type", "document")
    section = metadata.get("section", "general")
    return f"{source_id} | {company} | {quarter} FY{year} | {doc_type} | {section}"


def compact_citations(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    seen = set()
    citations: list[dict[str, str]] = []
    for record in records:
        source_id = record["source_id"]
        label = citation_label(source_id, record.get("metadata", {}))
        if label in seen:
            continue
        seen.add(label)
        citations.append({"source_id": source_id, "label": label})
    return citations
