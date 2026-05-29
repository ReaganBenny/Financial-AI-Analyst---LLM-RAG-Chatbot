"""Tests for app.rag.table_parser — markdown table extraction and risk inference."""
from __future__ import annotations

from app.rag.table_parser import (
    extract_table_statements,
    infer_risk_mentions,
    markdown_table_to_statements,
    maybe_attach_table_metadata,
)


class TestMarkdownTableToStatements:
    def test_simple_table(self) -> None:
        lines = [
            "| Metric | Q3 FY23 | Q3 FY24 |",
            "| --- | --- | --- |",
            "| Revenue | 2.10 | 2.42 |",
            "| Margin | 16.8% | 18.0% |",
        ]
        stmts = markdown_table_to_statements(lines, "performance")
        assert len(stmts) == 2
        assert "Revenue" in stmts[0]
        assert "performance" in stmts[0]

    def test_fewer_than_three_lines_returns_empty(self) -> None:
        lines = ["| A | B |", "| --- | --- |"]
        assert markdown_table_to_statements(lines, "s") == []

    def test_mismatched_column_count_skips_row(self) -> None:
        lines = [
            "| A | B |",
            "| --- | --- |",
            "| x | y |",
            "| p |",  # mismatched
        ]
        stmts = markdown_table_to_statements(lines, "test")
        assert len(stmts) == 1

    def test_empty_lines_list(self) -> None:
        assert markdown_table_to_statements([], "test") == []


class TestExtractTableStatements:
    def test_separates_table_from_narrative(self) -> None:
        text = (
            "Revenue was solid.\n"
            "| Metric | Value |\n"
            "| --- | --- |\n"
            "| Rev | 100 |\n"
            "More narrative.\n"
        )
        cleaned, stmts = extract_table_statements(text, "finance")
        assert "Revenue was solid" in cleaned
        assert "More narrative" in cleaned
        assert "| Metric" not in cleaned
        assert len(stmts) == 1

    def test_no_table_returns_original(self) -> None:
        text = "Just regular text.\nNo tables here."
        cleaned, stmts = extract_table_statements(text, "general")
        assert "Just regular text" in cleaned
        assert stmts == []

    def test_multiple_tables(self) -> None:
        text = (
            "| A | B |\n| --- | --- |\n| 1 | 2 |\n"
            "Gap\n"
            "| X | Y |\n| --- | --- |\n| 3 | 4 |\n"
        )
        _, stmts = extract_table_statements(text, "multi")
        assert len(stmts) == 2


class TestInferRiskMentions:
    def test_counts_keywords(self) -> None:
        text = "Regulatory risk and data privacy obligations. Regulatory compliance is important."
        result = infer_risk_mentions(text, ["regulatory", "data privacy"])
        assert result["regulatory"] == 2
        assert result["data privacy"] == 1

    def test_no_matches(self) -> None:
        result = infer_risk_mentions("Revenue grew 15%.", ["regulatory", "fx"])
        assert result == {}

    def test_case_insensitive(self) -> None:
        result = infer_risk_mentions("REGULATORY RISK", ["regulatory"])
        assert result["regulatory"] == 1


class TestMaybeAttachTableMetadata:
    def test_adds_content_kind_and_statement(self) -> None:
        meta = {"company": "TCS"}
        result = maybe_attach_table_metadata(meta, "Revenue -> 100")
        assert result["content_kind"] == "table_derived"
        assert result["table_statement"] == "Revenue -> 100"
        # Original dict should not be mutated
        assert "content_kind" not in meta
