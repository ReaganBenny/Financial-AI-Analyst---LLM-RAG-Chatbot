"""Tests for app.rag.citation — citation label generation and deduplication."""
from __future__ import annotations

from app.rag.citation import citation_label, compact_citations


class TestCitationLabel:
    def test_full_metadata(self) -> None:
        label = citation_label(
            "SRC_1",
            {
                "company": "TCS",
                "quarter": "Q3",
                "year": 2024,
                "document_type": "earnings_call",
                "section": "ceo_remarks",
            },
        )
        assert "TCS" in label
        assert "Q3" in label
        assert "2024" in label
        assert "earnings_call" in label
        assert "ceo_remarks" in label

    def test_missing_metadata_uses_defaults(self) -> None:
        label = citation_label("SRC_X", {})
        assert "Unknown" in label
        assert "NA" in label


class TestCompactCitations:
    def test_deduplicates(self) -> None:
        records = [
            {"source_id": "SRC_1", "metadata": {"company": "A"}},
            {"source_id": "SRC_1", "metadata": {"company": "A"}},
        ]
        citations = compact_citations(records)
        assert len(citations) == 1

    def test_preserves_order(self) -> None:
        records = [
            {"source_id": "SRC_1", "metadata": {"company": "A"}},
            {"source_id": "SRC_2", "metadata": {"company": "B"}},
        ]
        citations = compact_citations(records)
        assert len(citations) == 2
        assert citations[0]["source_id"] == "SRC_1"
        assert citations[1]["source_id"] == "SRC_2"

    def test_empty_records(self) -> None:
        assert compact_citations([]) == []
