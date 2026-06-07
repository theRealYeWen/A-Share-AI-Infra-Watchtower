from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import desc, select

from src.config import load_scoring_config, load_watchlist
from src.dashboard.i18n import tr, translate_dataframe, translate_flags, translate_value
from src.models.schema import (
    Alert,
    DailyPrice,
    DailyValuation,
    FinancialIndicator,
    RawApiResponse,
    Score,
    SessionLocal,
    Stock,
)
from src.scoring.price import add_price_indicators
from src.utils.paths import CONFIG_DIR


def _rows_to_df(rows: list[Any]) -> pd.DataFrame:
    return pd.DataFrame([{key: value for key, value in row.__dict__.items() if not key.startswith("_")} for row in rows])


def _json_loads(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return {}


def show_permission_warnings(lang: str) -> None:
    with SessionLocal() as session:
        rows = (
            session.execute(
                select(RawApiResponse)
                .where(RawApiResponse.error.is_not(None))
                .order_by(desc(RawApiResponse.created_at))
                .limit(5)
            )
            .scalars()
            .all()
        )
    permission_rows = [row for row in rows if row.error and any(token in row.error for token in ("权限", "permission", "积分", "抱歉"))]
    if permission_rows:
        st.warning(tr("permission_warning", lang))
        with st.expander(tr("latest_api_warnings", lang)):
            for row in permission_rows:
                st.write(f"{row.endpoint}: {row.error}")


def overview_page(lang: str = "en") -> None:
    st.subheader(tr("page_overview", lang))
    show_permission_warnings(lang)
    with SessionLocal() as session:
        stocks = session.execute(select(Stock).where(Stock.active.is_(True))).scalars().all()
        rows: list[dict[str, Any]] = []
        for stock in stocks:
            score = (
                session.execute(
                    select(Score).where(Score.ts_code == stock.ts_code).order_by(desc(Score.trade_date)).limit(1)
                )
                .scalars()
                .first()
            )
            price = (
                session.execute(
                    select(DailyPrice).where(DailyPrice.ts_code == stock.ts_code).order_by(desc(DailyPrice.trade_date)).limit(1)
                )
                .scalars()
                .first()
            )
            explanation = _json_loads(score.explanation_json if score else None)
            rows.append(
                {
                    "ts_code": stock.ts_code,
                    "name": stock.name,
                    "thesis_tag": stock.thesis_tag,
                    "latest_close": price.close if price else None,
                    "daily_change_pct": price.pct_chg if price else None,
                    "valuation_score": score.valuation_score if score else None,
                    "price_score": score.price_score if score else None,
                    "financial_score": score.financial_score if score else None,
                    "total_score": score.total_score if score else None,
                    "signal": score.signal if score else "NO_SCORE",
                    "risk_flags": ", ".join(explanation.get("risk_flags", [])),
                    "action_label": explanation.get("guidance_label"),
                    "last_update": score.trade_date if score else None,
                }
            )
    df = pd.DataFrame(rows)
    if df.empty:
        st.info(tr("no_watchlist_data", lang))
        return
    st.dataframe(translate_dataframe(df, lang), width="stretch", hide_index=True)


def stock_detail_page(lang: str = "en") -> None:
    st.subheader(tr("page_stock_detail", lang))
    with SessionLocal() as session:
        stocks = session.execute(select(Stock).where(Stock.active.is_(True)).order_by(Stock.ts_code)).scalars().all()
    if not stocks:
        st.info(tr("no_stocks_loaded", lang))
        return
    labels = {f"{stock.ts_code} {stock.name}": stock for stock in stocks}
    selected = st.selectbox(tr("stock", lang), list(labels.keys()))
    stock = labels[selected]
    scoring = load_scoring_config().model_dump()
    with SessionLocal() as session:
        prices = _rows_to_df(
            session.execute(select(DailyPrice).where(DailyPrice.ts_code == stock.ts_code).order_by(DailyPrice.trade_date))
            .scalars()
            .all()
        )
        valuations = _rows_to_df(
            session.execute(select(DailyValuation).where(DailyValuation.ts_code == stock.ts_code).order_by(DailyValuation.trade_date))
            .scalars()
            .all()
        )
        indicators = _rows_to_df(
            session.execute(
                select(FinancialIndicator).where(FinancialIndicator.ts_code == stock.ts_code).order_by(FinancialIndicator.end_date)
            )
            .scalars()
            .all()
        )
        score = (
            session.execute(select(Score).where(Score.ts_code == stock.ts_code).order_by(desc(Score.trade_date)).limit(1))
            .scalars()
            .first()
        )
        alerts = (
            session.execute(select(Alert).where(Alert.ts_code == stock.ts_code).order_by(desc(Alert.created_at)).limit(20))
            .scalars()
            .all()
        )

    if score:
        explanation = _json_loads(score.explanation_json)
        cols = st.columns(5)
        cols[0].metric(tr("total", lang), f"{score.total_score:.1f}", translate_value(score.signal, lang))
        cols[1].metric(tr("valuation", lang), f"{score.valuation_score:.1f}")
        cols[2].metric(tr("price", lang), f"{score.price_score:.1f}")
        cols[3].metric(tr("financial", lang), f"{score.financial_score:.1f}")
        cols[4].metric(
            tr("action", lang),
            translate_value(explanation.get("guidance_label", "Watch only"), lang),
        )
        if explanation.get("risk_flags"):
            st.warning(f"{tr('risk_flags', lang)}: {translate_flags(explanation['risk_flags'], lang)}")
        with st.expander(tr("current_signal_explanation", lang), expanded=True):
            for component_name, component in explanation.get("components", {}).items():
                st.markdown(f"**{tr(component_name, lang)}**")
                for reason in component.get("reasons", []):
                    st.write(f"- {reason}")
    else:
        st.info(tr("no_score", lang))

    if not prices.empty:
        prices = add_price_indicators(prices, scoring["price"])
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=prices["trade_date"], open=prices["open"], high=prices["high"], low=prices["low"], close=prices["close"], name="Price"))
        for ma in ("ma20", "ma60", "ma120"):
            if ma in prices:
                fig.add_trace(go.Scatter(x=prices["trade_date"], y=prices[ma], mode="lines", name=ma.upper()))
        fig.update_layout(
            title=tr("price_chart_title", lang),
            xaxis_title=tr("trade_date", lang),
            yaxis_title=tr("price", lang),
            height=460,
        )
        st.plotly_chart(fig, width="stretch")

    if not valuations.empty:
        val_fig = go.Figure()
        for col in ("pe_ttm", "pb", "ps_ttm"):
            if col in valuations:
                val_fig.add_trace(go.Scatter(x=valuations["trade_date"], y=valuations[col], mode="lines", name=col.upper()))
        val_fig.update_layout(title=tr("valuation_history", lang), height=360)
        st.plotly_chart(val_fig, width="stretch")

    if not indicators.empty:
        fin_fig = go.Figure()
        for col in ("q_sales_yoy", "q_netprofit_yoy", "grossprofit_margin", "ocfps"):
            if col in indicators:
                fin_fig.add_trace(go.Scatter(x=indicators["end_date"], y=indicators[col], mode="lines+markers", name=col))
        fin_fig.update_layout(title=tr("financial_trend", lang), height=360)
        st.plotly_chart(fin_fig, width="stretch")

    if alerts:
        st.markdown(f"**{tr('recent_alerts', lang)}**")
        st.dataframe(
            translate_dataframe(
                pd.DataFrame(
                    [
                        {
                            "created_at": alert.created_at,
                            "type": alert.alert_type,
                            "severity": alert.severity,
                            "message": alert.message,
                            "acknowledged": alert.acknowledged,
                        }
                        for alert in alerts
                    ]
                ),
                lang,
            ),
            width="stretch",
            hide_index=True,
        )


def alerts_page(lang: str = "en") -> None:
    st.subheader(tr("page_alerts", lang))
    with SessionLocal() as session:
        stocks = session.execute(select(Stock).order_by(Stock.ts_code)).scalars().all()
    all_label = tr("all", lang)
    stock_filter = st.selectbox(tr("stock", lang), [all_label] + [f"{stock.ts_code} {stock.name}" for stock in stocks])
    severity_options = [all_label, "high", "medium", "low"]
    severity_filter = st.selectbox(
        tr("severity", lang),
        severity_options,
        format_func=lambda value: translate_value(value, lang) if value != all_label else all_label,
    )
    status_keys = ["active", "acknowledged", "all"]
    acknowledged_filter = st.selectbox(tr("status", lang), status_keys, format_func=lambda key: tr(key, lang))
    with SessionLocal() as session:
        query = select(Alert).order_by(desc(Alert.created_at))
        if stock_filter != all_label:
            query = query.where(Alert.ts_code == stock_filter.split()[0])
        if severity_filter != all_label:
            query = query.where(Alert.severity == severity_filter)
        if acknowledged_filter == "active":
            query = query.where(Alert.acknowledged.is_(False))
        elif acknowledged_filter == "acknowledged":
            query = query.where(Alert.acknowledged.is_(True))
        alerts = session.execute(query.limit(200)).scalars().all()
    if not alerts:
        st.info(tr("no_alerts", lang))
        return
    st.dataframe(
        translate_dataframe(
            pd.DataFrame(
                [
                    {
                        "id": alert.id,
                        "created_at": alert.created_at,
                        "ts_code": alert.ts_code,
                        "type": alert.alert_type,
                        "severity": alert.severity,
                        "message": alert.message,
                        "acknowledged": alert.acknowledged,
                    }
                    for alert in alerts
                ]
            ),
            lang,
        ),
        width="stretch",
        hide_index=True,
    )


def config_page(lang: str = "en") -> None:
    st.subheader(tr("page_config", lang))
    st.caption(tr("config_caption", lang))
    watchlist_path = CONFIG_DIR / "watchlist.yaml"
    scoring_path = CONFIG_DIR / "scoring.yaml"
    tabs = st.tabs([tr("watchlist", lang), tr("scoring", lang)])
    with tabs[0]:
        st.code(Path(watchlist_path).read_text(encoding="utf-8"), language="yaml")
        st.dataframe(
            translate_dataframe(pd.DataFrame([stock.model_dump() for stock in load_watchlist().stocks]), lang),
            width="stretch",
            hide_index=True,
        )
    with tabs[1]:
        st.code(Path(scoring_path).read_text(encoding="utf-8"), language="yaml")
