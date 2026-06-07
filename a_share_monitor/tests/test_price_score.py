import pandas as pd

from src.config import load_scoring_config
from src.scoring.price import score_price


def _prices(close_values):
    dates = pd.date_range("2024-01-01", periods=len(close_values), freq="B").strftime("%Y%m%d")
    return pd.DataFrame(
        {
            "trade_date": dates,
            "open": close_values,
            "high": [value * 1.01 for value in close_values],
            "low": [value * 0.99 for value in close_values],
            "close": close_values,
            "vol": [1000] * len(close_values),
        }
    )


def test_price_score_when_stock_is_near_ma60():
    config = load_scoring_config().model_dump()["price"]
    closes = [100] * 220 + [120] * 20 + [104] * 20
    result = score_price(_prices(closes), config)
    assert result.score >= 15
    assert "price_overheated" not in result.risk_flags
    assert any("MA60 entry zone" in reason for reason in result.reasons)


def test_price_score_when_stock_is_overheated():
    config = load_scoring_config().model_dump()["price"]
    closes = [100] * 250 + [140] * 10
    result = score_price(_prices(closes), config)
    assert "price_overheated" in result.risk_flags
