from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class TimerResult:
    name: str
    duration_ms: float


class Timer:
    def __init__(self, name: str) -> None:
        self.name = name
        self.started_at = 0.0
        self.result = TimerResult(name=name, duration_ms=0.0)

    def __enter__(self) -> "Timer":
        self.started_at = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001
        ended = time.perf_counter()
        self.result.duration_ms = round((ended - self.started_at) * 1000, 2)
