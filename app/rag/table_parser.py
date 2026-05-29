from __future__ import annotations

from typing import Any


def markdown_table_to_statements(lines: list[str], section_name: str) -> list[str]:
    if len(lines) < 3:
        return []

    header = [cell.strip() for cell in lines[0].strip("|").split("|")]
    statements: list[str] = []

    for row in lines[2:]:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) != len(header):
            continue
        row_data = dict(zip(header, cells))
        label = row_data.get(header[0], "Metric")
        attributes = ", ".join(f"{k}: {v}" for k, v in row_data.items() if k != header[0])
        statements.append(f"[{section_name}] {label} -> {attributes}")
    return statements


def extract_table_statements(text: str, section_name: str) -> tuple[str, list[str]]:
    lines = text.splitlines()
    cleaned: list[str] = []
    table_buffer: list[str] = []
    statements: list[str] = []

    def flush_table() -> None:
        nonlocal table_buffer, statements
        if table_buffer:
            statements.extend(markdown_table_to_statements(table_buffer, section_name))
            table_buffer = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_buffer.append(stripped)
        else:
            flush_table()
            cleaned.append(line)

    flush_table()
    return "\n".join(cleaned).strip(), statements


def infer_risk_mentions(text: str, risk_keywords: list[str]) -> dict[str, int]:
    lowered = text.lower()
    counts: dict[str, int] = {}
    for keyword in risk_keywords:
        count = lowered.count(keyword.lower())
        if count > 0:
            counts[keyword] = count
    return counts


def maybe_attach_table_metadata(metadata: dict[str, Any], table_statement: str) -> dict[str, Any]:
    enriched = dict(metadata)
    enriched["content_kind"] = "table_derived"
    enriched["table_statement"] = table_statement
    return enriched
