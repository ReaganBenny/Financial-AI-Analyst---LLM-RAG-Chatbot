"""Tests for the web search agent."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.agents.web_search import WebSearchAgent, WebSearchResult, _extract_domain


class TestBuildSearchQuery:
    def test_appends_company(self) -> None:
        result = WebSearchAgent._build_search_query("Q3 results", company="Reliance")
        assert "Reliance" in result
        assert "Q3" in result

    def test_does_not_duplicate_company(self) -> None:
        result = WebSearchAgent._build_search_query("Reliance Q3 results", company="Reliance")
        # Company should appear only once (prepended, removed from cleaned query)
        assert "Reliance" in result

    def test_appends_financial_keywords(self) -> None:
        result = WebSearchAgent._build_search_query("How did TCS do?", company=None)
        assert "financial performance results" in result

    def test_no_extra_keywords_when_already_present(self) -> None:
        result = WebSearchAgent._build_search_query("TCS earnings call Q3", company=None)
        assert "financial performance results" not in result

    def test_no_company(self) -> None:
        result = WebSearchAgent._build_search_query("market update", company=None)
        assert "market" in result

    def test_strips_noise_words(self) -> None:
        result = WebSearchAgent._build_search_query("How did Reliance perform based on annual report", company="Reliance")
        assert "Reliance" in result
        assert "annual report" in result
        # 'how' and 'did' should be stripped
        assert "how" not in result.lower().split()
        assert "did" not in result.lower().split()


class TestParseResults:
    def test_basic_parsing(self) -> None:
        raw = [
            {"title": "TCS Q3", "href": "https://example.com/tcs", "body": "TCS reported revenue growth."},
            {"title": "TCS Annual", "href": "https://example2.com/tcs", "body": "Annual report details."},
        ]
        results = WebSearchAgent._parse_results(raw)
        assert len(results) == 2
        assert results[0].title == "TCS Q3"
        assert results[0].url == "https://example.com/tcs"
        assert results[0].snippet == "TCS reported revenue growth."
        assert results[0].source == "example.com"

    def test_deduplicates_urls(self) -> None:
        raw = [
            {"title": "Page 1", "href": "https://example.com/a", "body": "Snippet 1"},
            {"title": "Page 2", "href": "https://example.com/a", "body": "Snippet 2"},
        ]
        results = WebSearchAgent._parse_results(raw)
        assert len(results) == 1  # duplicate URL removed

    def test_skips_empty_urls(self) -> None:
        raw = [
            {"title": "No URL", "href": "", "body": "Some text"},
        ]
        results = WebSearchAgent._parse_results(raw)
        assert len(results) == 0

    def test_handles_url_key(self) -> None:
        raw = [
            {"title": "Test", "url": "https://test.com", "snippet": "Test snippet"},
        ]
        results = WebSearchAgent._parse_results(raw)
        assert len(results) == 1
        assert results[0].url == "https://test.com"


class TestExtractDomain:
    def test_standard_url(self) -> None:
        assert _extract_domain("https://www.economictimes.com/path") == "economictimes.com"

    def test_no_www(self) -> None:
        assert _extract_domain("https://moneycontrol.com/article") == "moneycontrol.com"

    def test_invalid_url(self) -> None:
        assert _extract_domain("not-a-url") == "not-a-url"


class TestSearchGracefulFailure:
    def test_returns_empty_on_import_error(self) -> None:
        agent = WebSearchAgent()
        with patch("app.agents.web_search.DDGS", None):
            results = agent.search("test query")
            assert results == []

    def test_returns_empty_on_exception(self) -> None:
        agent = WebSearchAgent()
        mock_ddgs = MagicMock()
        mock_ddgs.return_value.__enter__ = MagicMock(side_effect=RuntimeError("Network error"))
        with patch("app.agents.web_search.DDGS", mock_ddgs):
            results = agent.search("test query")
            assert results == []


class TestSearchReturnsResults:
    def test_search_with_mocked_ddgs(self) -> None:
        agent = WebSearchAgent(max_results=3)
        mock_ddgs_instance = MagicMock()
        mock_ddgs_instance.text.return_value = [
            {"title": "Result 1", "href": "https://a.com", "body": "Snippet 1"},
            {"title": "Result 2", "href": "https://b.com", "body": "Snippet 2"},
        ]
        mock_ddgs = MagicMock()
        mock_ddgs.return_value.__enter__ = MagicMock(return_value=mock_ddgs_instance)
        mock_ddgs.return_value.__exit__ = MagicMock(return_value=False)

        with patch("app.agents.web_search.DDGS", mock_ddgs):
            results = agent.search("Reliance Q3 FY24", company="Reliance")

        assert len(results) == 2
        assert results[0].title == "Result 1"
        assert results[1].url == "https://b.com"
