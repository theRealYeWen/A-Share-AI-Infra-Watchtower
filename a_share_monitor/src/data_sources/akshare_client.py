from __future__ import annotations

import logging
import time

import pandas as pd

LOGGER = logging.getLogger(__name__)


class AKShareClient:
    """Optional fallback client. It is intentionally lightweight so the app runs without it."""

    def __init__(self) -> None:
        try:
            import akshare as ak
        except ImportError:
            ak = None
            LOGGER.warning("AKShare is not installed; fallback data source is disabled.")
        self.ak = ak

    @property
    def available(self) -> bool:
        return self.ak is not None

    def daily_a_share(self, symbol: str, retries: int = 3) -> pd.DataFrame:
        if not self.available:
            return pd.DataFrame()
        code = symbol.split(".")[0]
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                return self.ak.stock_zh_a_hist(symbol=code, period="daily", adjust="")
            except Exception as exc:
                last_error = exc
                LOGGER.warning("AKShare fallback failed for %s on attempt %s/%s: %s", symbol, attempt, retries, exc)
                time.sleep(min(attempt * 2, 8))
        LOGGER.warning("AKShare fallback exhausted for %s: %s", symbol, last_error)
        return pd.DataFrame()
