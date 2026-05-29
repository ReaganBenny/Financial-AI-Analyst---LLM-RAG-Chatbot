from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class QuarterPeriod:
    quarter: str
    year: int


@dataclass
class TemporalIntent:
    is_comparison: bool
    periods: list[QuarterPeriod]


def parse_temporal_intent(query: str) -> TemporalIntent:
    text = query.lower()
    quarter_matches = re.findall(r"\bq([1-4])\b", text)
    fy_matches = re.findall(r"\bfy\s*([0-9]{2,4})\b", text)

    periods: list[QuarterPeriod] = []

    if quarter_matches and fy_matches:
        pair_count = min(len(quarter_matches), len(fy_matches))
        for i in range(pair_count):
            year = normalize_fy_year(fy_matches[i])
            periods.append(QuarterPeriod(quarter=f"Q{quarter_matches[i]}", year=year))

    yoy_requested = bool(re.search(r"\byoy\b|year over year|last year|vs last year", text))
    if yoy_requested and periods:
        base = periods[0]
        previous = QuarterPeriod(quarter=base.quarter, year=base.year - 1)
        if all(not (p.quarter == previous.quarter and p.year == previous.year) for p in periods):
            periods.append(previous)

    unique: list[QuarterPeriod] = []
    seen = set()
    for period in periods:
        key = (period.quarter, period.year)
        if key not in seen:
            seen.add(key)
            unique.append(period)

    return TemporalIntent(is_comparison=len(unique) > 1 or yoy_requested, periods=unique)


def normalize_fy_year(value: str) -> int:
    if len(value) == 2:
        prefix = 2000 if int(value) <= 50 else 1900
        return prefix + int(value)
    return int(value)
