from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from src.utils.paths import CONFIG_DIR, PROJECT_ROOT


class WatchStock(BaseModel):
    ts_code: str
    name: str
    thesis_tag: str
    industry: str | None = None
    market: str | None = None
    active: bool = True


class WatchlistConfig(BaseModel):
    stocks: list[WatchStock]


class SignalConfig(BaseModel):
    buy_candidate: int = 80
    watch_closely: int = 70
    tracking_only: int = 60


class ScoringConfig(BaseModel):
    signals: SignalConfig
    valuation: dict[str, Any] = Field(default_factory=dict)
    price: dict[str, Any] = Field(default_factory=dict)
    financial: dict[str, Any] = Field(default_factory=dict)
    alerts: dict[str, Any] = Field(default_factory=dict)


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


@lru_cache(maxsize=1)
def load_watchlist(path: Path | None = None) -> WatchlistConfig:
    return WatchlistConfig.model_validate(_load_yaml(path or CONFIG_DIR / "watchlist.yaml"))


@lru_cache(maxsize=1)
def load_scoring_config(path: Path | None = None) -> ScoringConfig:
    return ScoringConfig.model_validate(_load_yaml(path or CONFIG_DIR / "scoring.yaml"))


@lru_cache(maxsize=1)
def load_env() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
