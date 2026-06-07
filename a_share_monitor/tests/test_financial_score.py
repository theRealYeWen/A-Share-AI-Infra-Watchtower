import pandas as pd

from src.config import load_scoring_config
from src.scoring.financial import score_financials


def test_financial_score_with_improving_revenue_profit_margin_and_cashflow():
    config = load_scoring_config().model_dump()["financial"]
    indicators = pd.DataFrame(
        [
            {
                "ts_code": "000001.SZ",
                "ann_date": "20230430",
                "end_date": "20230331",
                "q_sales_yoy": 12,
                "q_netprofit_yoy": 15,
                "grossprofit_margin": 28,
                "ocfps": 0.4,
            },
            {
                "ts_code": "000001.SZ",
                "ann_date": "20240430",
                "end_date": "20240331",
                "q_sales_yoy": 30,
                "q_netprofit_yoy": 35,
                "grossprofit_margin": 31,
                "ocfps": 0.8,
            },
        ]
    )
    statements = pd.DataFrame(
        [
            {
                "ts_code": "000001.SZ",
                "ann_date": "20230430",
                "end_date": "20230331",
                "revenue": 100,
                "net_profit": 10,
                "operating_cashflow": 8,
                "inventory": 20,
                "accounts_receivable": 15,
            },
            {
                "ts_code": "000001.SZ",
                "ann_date": "20240430",
                "end_date": "20240331",
                "revenue": 130,
                "net_profit": 16,
                "operating_cashflow": 12,
                "inventory": 24,
                "accounts_receivable": 18,
            },
        ]
    )
    result = score_financials(indicators, statements, config)
    assert result.score == 40
    assert not result.risk_flags


def test_financial_score_with_deteriorating_margin_and_cashflow_warning():
    config = load_scoring_config().model_dump()["financial"]
    indicators = pd.DataFrame(
        [
            {
                "ts_code": "000001.SZ",
                "ann_date": "20230430",
                "end_date": "20230331",
                "q_sales_yoy": 25,
                "q_netprofit_yoy": 25,
                "grossprofit_margin": 35,
                "ocfps": 0.5,
            },
            {
                "ts_code": "000001.SZ",
                "ann_date": "20240430",
                "end_date": "20240331",
                "q_sales_yoy": 8,
                "q_netprofit_yoy": 5,
                "grossprofit_margin": 30,
                "ocfps": -0.2,
            },
        ]
    )
    statements = pd.DataFrame(
        [
            {
                "ts_code": "000001.SZ",
                "ann_date": "20230430",
                "end_date": "20230331",
                "revenue": 100,
                "net_profit": 10,
                "operating_cashflow": 8,
                "inventory": 20,
                "accounts_receivable": 15,
            },
            {
                "ts_code": "000001.SZ",
                "ann_date": "20240430",
                "end_date": "20240331",
                "revenue": 108,
                "net_profit": 11,
                "operating_cashflow": -3,
                "inventory": 50,
                "accounts_receivable": 40,
            },
        ]
    )
    result = score_financials(indicators, statements, config)
    assert "margin_deterioration" in result.risk_flags
    assert "cashflow_warning" in result.risk_flags
    assert "inventory_receivables_warning" in result.risk_flags
