from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import select

from src.data_sources.tushare_client import TushareClient, TusharePermissionError
from src.jobs.init_db import run as init_db_run
from src.models.db import upsert_dataframe
from src.models.schema import FinancialIndicator, FinancialStatement, SessionLocal, Stock
from src.utils.dates import days_ago_yyyymmdd, today_yyyymmdd
from src.utils.logging import setup_logging

LOGGER = logging.getLogger(__name__)


def _merge_statements(income: pd.DataFrame, balance: pd.DataFrame, cashflow: pd.DataFrame) -> pd.DataFrame:
    keys = ["ts_code", "ann_date", "end_date"]
    income = income.rename(
        columns={
            "operate_profit": "operating_profit",
            "n_income_attr_p": "net_profit",
            "n_income": "deducted_net_profit",
        }
    )
    balance = balance.rename(
        columns={
            "inventories": "inventory",
            "accounts_receiv": "accounts_receivable",
            "total_liab": "total_liabilities",
        }
    )
    cashflow = cashflow.rename(columns={"n_cashflow_act": "operating_cashflow"})
    frames = [income, balance, cashflow]
    result = pd.DataFrame(columns=keys)
    for frame in frames:
        if not frame.empty:
            result = result.merge(frame, on=keys, how="outer") if not result.empty else frame.copy()
    keep = [
        "ts_code",
        "ann_date",
        "end_date",
        "revenue",
        "operating_profit",
        "net_profit",
        "deducted_net_profit",
        "operating_cashflow",
        "inventory",
        "accounts_receivable",
        "total_assets",
        "total_liabilities",
    ]
    return result[[col for col in keep if col in result.columns]] if not result.empty else result


def run(start_date: str | None = None, end_date: str | None = None) -> None:
    setup_logging()
    init_db_run()
    start = start_date or days_ago_yyyymmdd(1400)
    end = end_date or today_yyyymmdd()
    with SessionLocal() as session:
        client = TushareClient(session=session)
        stocks = session.execute(select(Stock).where(Stock.active.is_(True))).scalars().all()
        for stock in stocks:
            try:
                indicators = client.fina_indicator(stock.ts_code, start, end)
                upsert_dataframe(session, FinancialIndicator, indicators, ["ts_code", "end_date", "ann_date"])
                income = client.income(stock.ts_code, start, end)
                balance = client.balancesheet(stock.ts_code, start, end)
                cashflow = client.cashflow(stock.ts_code, start, end)
                statements = _merge_statements(income, balance, cashflow)
                upsert_dataframe(session, FinancialStatement, statements, ["ts_code", "end_date", "ann_date"])
                session.commit()
                LOGGER.info("Updated financial data for %s.", stock.ts_code)
            except TusharePermissionError as exc:
                session.commit()
                LOGGER.warning("Financial endpoint permission warning for %s: %s", stock.ts_code, exc)
            except Exception as exc:
                session.rollback()
                LOGGER.warning("Financial update failed for %s %s: %s", stock.ts_code, stock.name, exc)


if __name__ == "__main__":
    run()
