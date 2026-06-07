from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import select

from src.config import load_watchlist
from src.data_sources.akshare_client import AKShareClient
from src.data_sources.tushare_client import TushareClient
from src.jobs.init_db import run as init_db_run
from src.models.db import upsert_dataframe, upsert_one
from src.models.schema import DailyPrice, DailyValuation, SessionLocal, Stock
from src.utils.dates import days_ago_yyyymmdd, today_yyyymmdd
from src.utils.logging import setup_logging

LOGGER = logging.getLogger(__name__)


def _akshare_to_daily_price(ts_code: str, df: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    result = df.rename(
        columns={
            "日期": "trade_date",
            "开盘": "open",
            "最高": "high",
            "最低": "low",
            "收盘": "close",
            "成交量": "vol",
            "成交额": "amount",
            "涨跌幅": "pct_chg",
            "涨跌额": "change",
        }
    ).copy()
    result["trade_date"] = pd.to_datetime(result["trade_date"]).dt.strftime("%Y%m%d")
    result["ts_code"] = ts_code
    result = result[(result["trade_date"] >= start_date) & (result["trade_date"] <= end_date)]
    result = result.sort_values("trade_date")
    result["pre_close"] = result["close"].shift(1)
    keep = ["ts_code", "trade_date", "open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount"]
    return result[keep]


def run(start_date: str | None = None, end_date: str | None = None) -> None:
    setup_logging()
    init_db_run()
    start = start_date or days_ago_yyyymmdd(900)
    end = end_date or today_yyyymmdd()
    watchlist = load_watchlist()
    with SessionLocal() as session:
        client = TushareClient(session=session)
        akshare_client = AKShareClient()
        try:
            basics = client.stock_basic()
            for row in basics.to_dict("records"):
                if row.get("ts_code") in {stock.ts_code for stock in watchlist.stocks}:
                    existing = next((stock for stock in watchlist.stocks if stock.ts_code == row.get("ts_code")), None)
                    upsert_one(
                        session,
                        Stock,
                        {
                            "ts_code": row.get("ts_code"),
                            "name": row.get("name") or (existing.name if existing else row.get("ts_code")),
                            "industry": row.get("industry"),
                            "market": row.get("market"),
                            "thesis_tag": existing.thesis_tag if existing else None,
                            "active": True,
                        },
                        ["ts_code"],
                    )
        except Exception as exc:
            LOGGER.warning("Stock metadata update failed; continuing with watchlist names: %s", exc)

        stocks = session.execute(select(Stock).where(Stock.active.is_(True))).scalars().all()
        for stock in stocks:
            count_prices = 0
            count_vals = 0
            try:
                prices = client.daily(stock.ts_code, start, end)
                count_prices = upsert_dataframe(session, DailyPrice, prices, ["ts_code", "trade_date"])
            except Exception as exc:
                session.rollback()
                LOGGER.warning("Tushare daily update failed for %s %s: %s", stock.ts_code, stock.name, exc)
                if akshare_client.available:
                    try:
                        fallback = _akshare_to_daily_price(stock.ts_code, akshare_client.daily_a_share(stock.ts_code), start, end)
                        count_prices = upsert_dataframe(session, DailyPrice, fallback, ["ts_code", "trade_date"])
                        session.commit()
                        LOGGER.info("AKShare fallback updated %s with %s price rows.", stock.ts_code, count_prices)
                    except Exception as fallback_exc:
                        session.rollback()
                        LOGGER.warning("AKShare fallback failed for %s %s: %s", stock.ts_code, stock.name, fallback_exc)
            try:
                valuations = client.daily_basic(stock.ts_code, start, end)
                count_vals = upsert_dataframe(session, DailyValuation, valuations, ["ts_code", "trade_date"])
                session.commit()
            except Exception as exc:
                session.rollback()
                LOGGER.warning("Valuation update failed for %s %s: %s", stock.ts_code, stock.name, exc)
            LOGGER.info("Updated %s: %s price rows, %s valuation rows.", stock.ts_code, count_prices, count_vals)


if __name__ == "__main__":
    run()
