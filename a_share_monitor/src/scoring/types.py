from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ScoreResult:
    score: float
    reasons: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    insufficient_data: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "reasons": self.reasons,
            "risk_flags": self.risk_flags,
            "metrics": self.metrics,
            "insufficient_data": self.insufficient_data,
        }


def is_missing(value: Any) -> bool:
    try:
        return value is None or value != value
    except TypeError:
        return value is None
