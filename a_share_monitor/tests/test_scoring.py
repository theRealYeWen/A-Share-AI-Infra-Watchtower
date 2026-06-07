import pandas as pd

from src.config import load_scoring_config
from src.scoring.financial import score_financials
from src.scoring.price import score_price
from src.scoring.total_score import classify_signal, combine_scores
from src.scoring.types import ScoreResult
from src.scoring.valuation import score_valuation


def cfg():
    return load_scoring_config().model_dump()


def test_valuation_score_with_normal_data():
    config = cfg()["valuation"]
    dates = pd.date_range("2021-01-01", periods=756, freq="B").strftime("%Y%m%d")
    history = pd.DataFrame(
        {
            "trade_date": dates,
            "pe_ttm": [30 + i * 0.03 for i in range(755)] + [40],
            "pb": [2 + i * 0.002 for i in range(755)] + [2.5],
            "ps_ttm": [3 + i * 0.002 for i in range(755)] + [3.5],
        }
    )
    latest_financial = pd.Series({"q_netprofit_yoy": 50})
    result = score_valuation(history, latest_financial, config)
    assert result.score >= 25
    assert "insufficient_data" not in result.risk_flags


def test_valuation_score_with_negative_pe():
    config = cfg()["valuation"]
    dates = pd.date_range("2021-01-01", periods=300, freq="B").strftime("%Y%m%d")
    history = pd.DataFrame({"trade_date": dates, "pe_ttm": [20] * 299 + [-5], "pb": [2] * 300, "ps_ttm": [3] * 300})
    result = score_valuation(history, pd.Series({"q_netprofit_yoy": 50}), config)
    assert "valuation_extreme" in result.risk_flags
    assert all("non-positive" in reason or "PE-TTM" not in reason for reason in result.reasons)


def test_total_signal_classification():
    config = cfg()
    assert classify_signal(82, [], False, config) == "BUY_CANDIDATE"
    assert classify_signal(82, ["price_overheated"], False, config) == "WATCH_CLOSELY"
    assert classify_signal(65, [], False, config) == "TRACKING_ONLY"
    assert classify_signal(55, [], False, config) == "DO_NOT_BUY"


def test_insufficient_data_behavior():
    config = cfg()
    combined = combine_scores(
        ScoreResult(30),
        ScoreResult(30),
        ScoreResult(25, risk_flags=["insufficient_data"], insufficient_data=True),
        config,
    )
    assert combined["total_score"] >= 80
    assert combined["signal"] != "BUY_CANDIDATE"
