from app.rag.temporal import parse_temporal_intent


def test_detects_yoy_periods() -> None:
    intent = parse_temporal_intent("Compare Q3 FY24 performance vs last year")
    pairs = {(period.quarter, period.year) for period in intent.periods}
    assert ("Q3", 2024) in pairs
    assert ("Q3", 2023) in pairs


def test_parses_explicit_two_periods() -> None:
    intent = parse_temporal_intent("Compare Q2 FY24 and Q2 FY23")
    assert len(intent.periods) == 2
