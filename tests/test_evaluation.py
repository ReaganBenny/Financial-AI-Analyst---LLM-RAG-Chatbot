"""Tests for app.evaluation — faithfulness, relevance, and latency modules."""
from __future__ import annotations

import time

from app.evaluation.faithfulness import faithfulness_score
from app.evaluation.latency import Timer
from app.evaluation.relevance import context_relevance_score


class TestFaithfulness:
    def test_perfect_overlap(self) -> None:
        answer = "Revenue was INR 2.42 trillion."
        chunks = [{"text": "Revenue was INR 2.42 trillion in Q3 FY24."}]
        score = faithfulness_score(answer, chunks)
        assert score > 0.5

    def test_no_overlap(self) -> None:
        answer = "The weather was sunny today."
        chunks = [{"text": "Revenue grew by 15 percent year over year."}]
        score = faithfulness_score(answer, chunks)
        assert score <= 0.5

    def test_empty_answer(self) -> None:
        assert faithfulness_score("", [{"text": "some text"}]) == 0.0

    def test_empty_chunks(self) -> None:
        assert faithfulness_score("some answer", []) == 0.0

    def test_whitespace_answer(self) -> None:
        assert faithfulness_score("   ", [{"text": "text"}]) == 0.0


class TestRelevance:
    def test_high_relevance(self) -> None:
        query = "Reliance revenue Q3"
        chunks = [
            {"text": "Reliance reported revenue in Q3 at INR 2.42 trillion."}
        ]
        score = context_relevance_score(query, chunks)
        assert score > 0.5

    def test_low_relevance(self) -> None:
        query = "Reliance revenue"
        chunks = [{"text": "The weather forecast shows rain tomorrow afternoon."}]
        score = context_relevance_score(query, chunks)
        assert score < 0.5

    def test_empty_query(self) -> None:
        # All short tokens are filtered out → no query terms
        assert context_relevance_score("", [{"text": "text"}]) == 0.0

    def test_empty_chunks(self) -> None:
        assert context_relevance_score("query here", []) == 0.0


class TestTimer:
    def test_measures_duration(self) -> None:
        with Timer("test") as t:
            time.sleep(0.05)
        assert t.result.duration_ms >= 40  # at least ~50ms
        assert t.result.name == "test"

    def test_zero_duration_if_instant(self) -> None:
        with Timer("fast") as t:
            pass
        assert t.result.duration_ms >= 0
        assert t.result.duration_ms < 100  # should be near-zero
