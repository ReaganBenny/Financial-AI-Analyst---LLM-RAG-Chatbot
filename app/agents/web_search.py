"""Web search agent using DuckDuckGo for live financial information retrieval."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

try:
    from duckduckgo_search import DDGS
except ImportError:  # pragma: no cover
    DDGS = None  # type: ignore[assignment]


@dataclass
class WebSearchResult:
    """A single web search result."""

    title: str
    url: str
    snippet: str
    source: str = ""


FINANCIAL_KEYWORDS = [
    "financial results",
    "earnings",
    "revenue",
    "quarterly report",
    "annual report",
    "investor relations",
]

# Words to strip from the raw user query before building a web search
_NOISE_WORDS = {
    "how", "did", "does", "do", "what", "is", "are", "was", "were",
    "the", "a", "an", "of", "in", "on", "for", "to", "and", "or",
    "based", "its", "their", "this", "that", "with", "from", "by",
    "about", "can", "could", "would", "should", "has", "have", "had",
    "been", "be", "will", "shall", "may", "might", "tell", "me",
    "please", "give", "show", "explain", "describe",
}


class WebSearchAgent:
    """Agent that searches the web for company financial information.

    Uses DuckDuckGo (free, no API key) with automatic fallback to an empty
    result list on any failure so the RAG pipeline degrades gracefully.
    """

    def __init__(self, max_results: int = 5) -> None:
        self._max_results = max_results

    # ── public API ──────────────────────────────────────────

    def search(
        self,
        query: str,
        company: str | None = None,
        max_results: int | None = None,
    ) -> list[WebSearchResult]:
        """Run a web search and return normalised results.

        Args:
            query: The user's original question.
            company: Optional company name for targeted search.
            max_results: Override the default max_results.

        Returns:
            A list of ``WebSearchResult`` objects, possibly empty on error.
        """
        if DDGS is None:
            logger.warning("duckduckgo-search is not installed; skipping web search.")
            return []

        search_query = self._build_search_query(query, company)
        limit = max_results or self._max_results

        try:
            with DDGS() as ddgs:
                raw_results = list(ddgs.text(
                    search_query,
                    max_results=limit,
                    region="in-en",  # India / English to avoid irrelevant results
                ))
            results = self._parse_results(raw_results)
            # Post-filter: remove non-English results
            results = [r for r in results if _is_likely_english(r.title + " " + r.snippet)]
            return results
        except Exception:
            logger.exception("Web search failed; returning empty results.")
            return []

    # ── internals ───────────────────────────────────────────

    @staticmethod
    def _build_search_query(query: str, company: str | None = None) -> str:
        """Build an optimised search string for financial web search.

        Strips noise words, prepends company name, and appends financial
        context keywords for relevant results.
        """
        # Strip noise words from the query to get meaningful terms
        words = query.split()
        meaningful = [w for w in words if w.lower().strip("?.,!") not in _NOISE_WORDS]
        cleaned_query = " ".join(meaningful) if meaningful else query

        parts: list[str] = []
        if company:
            # Always lead with company name for focused results
            parts.append(company)
            # Remove company from cleaned query to avoid duplication
            cleaned_lower = cleaned_query.lower()
            if company.lower() in cleaned_lower:
                cleaned_query = re.sub(
                    re.escape(company), "", cleaned_query, flags=re.IGNORECASE
                ).strip()

        if cleaned_query:
            parts.append(cleaned_query)

        # Append financial context if not already present
        full_query_lower = " ".join(parts).lower()
        has_fin_keyword = any(kw in full_query_lower for kw in FINANCIAL_KEYWORDS)
        if not has_fin_keyword:
            parts.append("financial performance results")

        return " ".join(parts)

    @staticmethod
    def _parse_results(raw_results: list[dict[str, Any]]) -> list[WebSearchResult]:
        """Normalise raw DuckDuckGo results into ``WebSearchResult`` objects."""
        results: list[WebSearchResult] = []
        seen_urls: set[str] = set()

        for item in raw_results:
            url = (item.get("href") or item.get("url") or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            title = (item.get("title") or "").strip()
            snippet = (item.get("body") or item.get("snippet") or "").strip()

            # Derive a short source label from the URL domain
            source = _extract_domain(url)

            results.append(
                WebSearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source=source,
                )
            )

        return results


def _extract_domain(url: str) -> str:
    """Return a human-friendly domain label e.g. ``economictimes.com``."""
    match = re.search(r"https?://(?:www\.)?([^/]+)", url)
    return match.group(1) if match else url


def _is_likely_english(text: str) -> bool:
    """Heuristic check: returns True if the text is predominantly ASCII/Latin."""
    if not text:
        return False
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    return (ascii_chars / len(text)) > 0.7

