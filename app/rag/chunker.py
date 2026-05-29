from __future__ import annotations

import hashlib
import re
from typing import Any

from app.rag.table_parser import extract_table_statements, maybe_attach_table_metadata


def normalize_section_name(value: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", value.lower()).strip("_") or "general"


def split_into_sections(text: str) -> list[tuple[str, str]]:
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = [("general", [])]

    for line in lines:
        stripped = line.strip()
        heading_like = bool(re.match(r"^(#+\s+.+|[A-Z][A-Z0-9\s&-]{4,}:?)$", stripped))
        if heading_like:
            section_name = stripped.strip("# ").strip(":")
            sections.append((normalize_section_name(section_name), []))
            continue
        sections[-1][1].append(line)

    finalized: list[tuple[str, str]] = []
    for section, content_lines in sections:
        content = "\n".join(content_lines).strip()
        if content:
            finalized.append((section, content))
    return finalized


def create_chunks(
    document_id: str,
    text: str,
    base_metadata: dict[str, Any],
    source_id: str,
    max_chunk_chars: int,
    overlap_chars: int,
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []

    for section_name, section_text in split_into_sections(text):
        cleaned_text, table_statements = extract_table_statements(section_text, section_name)
        metadata = dict(base_metadata)
        metadata["section"] = section_name

        chunked_section = sliding_window_chunks(cleaned_text, max_chunk_chars=max_chunk_chars, overlap_chars=overlap_chars)
        for index, chunk_text in enumerate(chunked_section):
            chunk_id = build_chunk_id(document_id, section_name, index, chunk_text)
            chunks.append(
                {
                    "id": chunk_id,
                    "text": chunk_text,
                    "metadata": dict(metadata),
                    "source_id": source_id,
                }
            )

        for idx, statement in enumerate(table_statements):
            statement_id = build_chunk_id(document_id, f"{section_name}_table", idx, statement)
            chunks.append(
                {
                    "id": statement_id,
                    "text": statement,
                    "metadata": maybe_attach_table_metadata(metadata, statement),
                    "source_id": source_id,
                }
            )

    return chunks


def sliding_window_chunks(text: str, max_chunk_chars: int, overlap_chars: int) -> list[str]:
    if len(text) <= max_chunk_chars:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chunk_chars, len(text))
        snippet = text[start:end].strip()
        if snippet:
            chunks.append(snippet)
        if end == len(text):
            break
        start = max(0, end - overlap_chars)
    return chunks


def build_chunk_id(document_id: str, section_name: str, index: int, content: str) -> str:
    digest = hashlib.sha1(content.encode("utf-8")).hexdigest()[:12]
    return f"{document_id}:{section_name}:{index}:{digest}"
