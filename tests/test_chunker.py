"""Tests for app.rag.chunker — section splitting, sliding window, and chunk creation."""
from __future__ import annotations

from app.rag.chunker import (
    build_chunk_id,
    create_chunks,
    normalize_section_name,
    sliding_window_chunks,
    split_into_sections,
)


class TestNormalizeSectionName:
    def test_lowercases_and_replaces_special_chars(self) -> None:
        assert normalize_section_name("Risk Factors") == "risk_factors"

    def test_strips_leading_trailing_underscores(self) -> None:
        assert normalize_section_name("  ## Title:  ") == "title"

    def test_empty_returns_general(self) -> None:
        assert normalize_section_name("") == "general"

    def test_special_characters(self) -> None:
        result = normalize_section_name("M&A Activity")
        assert "m" in result
        assert "a_activity" in result


class TestSplitIntoSections:
    def test_single_section_no_heading(self) -> None:
        text = "This is just plain text.\nSecond line."
        sections = split_into_sections(text)
        assert len(sections) == 1
        assert sections[0][0] == "general"

    def test_multiple_sections_with_headings(self) -> None:
        text = "# Management Commentary\nRevenue grew.\n\n# Risk Factors\nRegulatory risk.\n"
        sections = split_into_sections(text)
        assert len(sections) == 2
        names = [s[0] for s in sections]
        assert "management_commentary" in names
        assert "risk_factors" in names

    def test_uppercase_heading(self) -> None:
        text = "RISK FACTORS\nSome risk text here."
        sections = split_into_sections(text)
        assert any("risk_factors" in name for name, _ in sections)

    def test_empty_sections_are_dropped(self) -> None:
        text = "# Empty Section\n# Another Empty\n# Has Content\nActual content."
        sections = split_into_sections(text)
        assert len(sections) == 1
        assert sections[0][0] == "has_content"


class TestSlidingWindowChunks:
    def test_short_text_returns_single_chunk(self) -> None:
        text = "Short text."
        result = sliding_window_chunks(text, max_chunk_chars=100, overlap_chars=20)
        assert len(result) == 1
        assert result[0] == text

    def test_long_text_produces_overlapping_chunks(self) -> None:
        text = "A" * 300
        chunks = sliding_window_chunks(text, max_chunk_chars=100, overlap_chars=30)
        assert len(chunks) > 1
        # Each chunk should be at most max_chunk_chars
        for chunk in chunks:
            assert len(chunk) <= 100

    def test_overlap_is_present(self) -> None:
        text = "ABCDEFGHIJ" * 20  # 200 chars
        chunks = sliding_window_chunks(text, max_chunk_chars=60, overlap_chars=20)
        assert len(chunks) >= 3
        # Verify consecutive chunks share some content (overlap)
        for i in range(len(chunks) - 1):
            tail = chunks[i][-20:]
            assert tail in chunks[i + 1]

    def test_empty_text(self) -> None:
        result = sliding_window_chunks("", max_chunk_chars=100, overlap_chars=20)
        assert result == [""]


class TestBuildChunkId:
    def test_deterministic(self) -> None:
        id1 = build_chunk_id("doc1", "general", 0, "hello")
        id2 = build_chunk_id("doc1", "general", 0, "hello")
        assert id1 == id2

    def test_different_content_produces_different_id(self) -> None:
        id1 = build_chunk_id("doc1", "general", 0, "hello")
        id2 = build_chunk_id("doc1", "general", 0, "world")
        assert id1 != id2

    def test_format(self) -> None:
        chunk_id = build_chunk_id("doc1", "risk_factors", 2, "sample content")
        assert chunk_id.startswith("doc1:risk_factors:2:")


class TestCreateChunks:
    def test_produces_chunks_from_document(self) -> None:
        text = (
            "# Summary\nRevenue was $1B.\n\n"
            "# Risk Factors\nRegulatory risk.\n"
        )
        chunks = create_chunks(
            document_id="doc1",
            text=text,
            base_metadata={"company": "TestCo", "year": 2024},
            source_id="src_1",
            max_chunk_chars=1000,
            overlap_chars=100,
        )
        assert len(chunks) >= 2
        for chunk in chunks:
            assert "id" in chunk
            assert "text" in chunk
            assert "metadata" in chunk
            assert "source_id" in chunk
            assert chunk["metadata"]["company"] == "TestCo"

    def test_table_rows_become_separate_chunks(self) -> None:
        text = (
            "# Financial Data\n"
            "| Metric | Value |\n"
            "| --- | --- |\n"
            "| Revenue | 100 |\n"
            "| Profit | 20 |\n"
        )
        chunks = create_chunks(
            document_id="doc2",
            text=text,
            base_metadata={"company": "X"},
            source_id="src_2",
            max_chunk_chars=1000,
            overlap_chars=100,
        )
        table_chunks = [c for c in chunks if "table_derived" in str(c["metadata"].get("content_kind", ""))]
        assert len(table_chunks) == 2
