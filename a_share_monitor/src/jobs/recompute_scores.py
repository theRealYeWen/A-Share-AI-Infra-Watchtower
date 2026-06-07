from __future__ import annotations

import json
import logging
from typing import Any

import pandas as pd
from sqlalchemy import desc, select

from src.alerts.notifier import generate_alerts_for_score
from src.config import load_scoring_config
from src.jobs.init_db import run as init_db_run
from src.models.db import upsert_one
from src.models.schema import DailyPrice, DailyValuation, FinancialIndicator, FinancialStatement, Score, SessionLocal, Stock
from src.scoring.financial import score_financials
from src.scoring.price import score_price
from src.scoring.total_score import combine_scores
from src.scoring.valuation import score_valuation
from src.utils.logging import setup_logging

LOGGER = logging.getLogger(__name__)


def _rows_to_df(rows: list[Any]) -> pd.DataFrame:
    return pd.DataFrame([{key: value for key, value in row.__dict__.items() if not key.startswith("_")} for row in rows])


def _previous_score(session, ts_code: str, latest_trade_date: str) -> Score | None:
    return (
        session.execute(
            select(Score)
            .where(Score.ts_code == ts_code)
            .where(Score.trade_date < latest_trade_date)
            .order_by(desc(Score.trade_date))
            .limit(1)
        )
        .scalars()
        .first()
    )


def run() -> None:
    setup_logging()
    init_db_run()
    scoring = load_scoring_config().model_dump()
    with SessionLocal() as session:
        stocks = session.execute(select(Stock).where(Stock.active.is_(True))).scalars().all()
        for stock in stocks:
            prices = _rows_to_df(
                session.execute(
                    select(DailyPrice).where(DailyPrice.ts_code == stock.ts_code).order_by(DailyPrice.trade_date)
                )
                .scalars()
                .all()
            )
            valuations = _rows_to_df(
                session.execute(
                    select(DailyValuation).where(DailyValuation.ts_code == stock.ts_code).order_by(DailyValuation.trade_date)
                )
                .scalars()
                .all()
            )
            indicators = _rows_to_df(
                session.execute(
                    select(FinancialIndicator)
                    .where(FinancialIndicator.ts_code == stock.ts_code)
                    .order_by(FinancialIndicator.end_date, FinancialIndicator.ann_date)
                )
                .scalars()
                .all()
            )
            statements = _rows_to_df(
                session.execute(
                    select(FinancialStatement)
                    .where(FinancialStatement.ts_code == stock.ts_code)
                    .order_by(FinancialStatement.end_date, FinancialStatement.ann_date)
                )
                .scalars()
                .all()
            )
            if prices.empty and valuations.empty and indicators.empty:
                LOGGER.info("Skipping %s because no data is available.", stock.ts_code)
                continue
            latest_trade_date = (
                valuations["trade_date"].max()
                if not valuations.empty
                else prices["trade_date"].max()
                if not prices.empty
                else indicators["ann_date"].max()
            )
            latest_financial = indicators.iloc[-1] if not indicators.empty else None
            valuation_result = score_valuation(valuations, latest_financial, scoring["valuation"])
            price_result = score_price(prices, scoring["price"])
            financial_result = score_financials(indicators, statements, scoring["financial"])
            combined = combine_scores(valuation_result, price_result, financial_result, scoring)
            previous = _previous_score(session, stock.ts_code, str(latest_trade_date))
            previous_explanation = None
            if previous is not None:
                try:
                    previous_explanation = json.loads(previous.explanation_json)
                except json.JSONDecodeError:
                    previous_explanation = None
            upsert_one(
                session,
                Score,
                {
                    "ts_code": stock.ts_code,
                    "trade_date": str(latest_trade_date),
                    "valuation_score": combined["valuation_score"],
                    "price_score": combined["price_score"],
                    "financial_score": combined["financial_score"],
                    "total_score": combined["total_score"],
                    "signal": combined["signal"],
                    "explanation_json": json.dumps(combined, ensure_ascii=False),
                },
                ["ts_code", "trade_date"],
            )
            generate_alerts_for_score(session, stock.ts_code, stock.name, combined, previous, previous_explanation, scoring)
            session.commit()
            LOGGER.info("%s %s scored %.1f as %s.", stock.ts_code, stock.name, combined["total_score"], combined["signal"])


if __name__ == "__main__":
    run()
