from __future__ import annotations

import pandas as pd

from src.scoring.types import ScoreResult, is_missing


def _first_available(row: pd.Series, columns: tuple[str, ...]) -> float | None:
    for col in columns:
        value = row.get(col)
        if not is_missing(value):
            return float(value)
    return None


def _growth(current: float | None, previous: float | None) -> float | None:
    if current is None or previous in (None, 0):
        return None
    return (current - previous) / abs(previous) * 100


def score_financials(
    indicators: pd.DataFrame,
    statements: pd.DataFrame,
    config: dict,
) -> ScoreResult:
    """Score latest financial data against growth, margin, cashflow, and balance-sheet discipline."""
    if indicators.empty:
        return ScoreResult(
            score=0,
            reasons=["No financial indicators are available."],
            risk_flags=["insufficient_data"],
            insufficient_data=True,
        )

    ind = indicators.sort_values(["end_date", "ann_date"]).copy()
    latest = ind.iloc[-1]
    previous_same_period = ind[ind["end_date"].str[-4:] == str(latest["end_date"])[-4:]]
    previous = previous_same_period.iloc[-2] if len(previous_same_period) >= 2 else (ind.iloc[-2] if len(ind) >= 2 else None)
    stmt = statements.sort_values(["end_date", "ann_date"]).copy() if not statements.empty else pd.DataFrame()
    latest_stmt = stmt.iloc[-1] if not stmt.empty else None
    previous_stmt = stmt.iloc[-2] if len(stmt) >= 2 else None

    reasons: list[str] = []
    flags: list[str] = []
    metrics: dict[str, float | None] = {}
    score = 0.0

    rev_growth = _first_available(latest, ("q_sales_yoy", "yoy_sales"))
    profit_growth = _first_available(latest, ("q_netprofit_yoy", "yoy_net_profit"))
    metrics["revenue_growth_percent"] = rev_growth
    metrics["profit_growth_percent"] = profit_growth

    rev_rule = config.get("revenue_growth", {})
    if rev_growth is None:
        reasons.append("Revenue growth is missing.")
    elif rev_growth > float(rev_rule.get("good", 20)):
        pts = float(rev_rule.get("good_points", 10))
        score += pts
        reasons.append(f"Revenue growth is {rev_growth:.1f}%, above the good threshold (+{pts:g}).")
    elif rev_growth > float(rev_rule.get("fair", 10)):
        pts = float(rev_rule.get("fair_points", 5))
        score += pts
        reasons.append(f"Revenue growth is {rev_growth:.1f}%, above the fair threshold (+{pts:g}).")
    else:
        reasons.append(f"Revenue growth is {rev_growth:.1f}%, below the fair threshold.")

    profit_rule = config.get("profit_growth", {})
    if profit_growth is None:
        reasons.append("Recurring profit growth is missing.")
    elif profit_growth > float(profit_rule.get("good", 20)):
        pts = float(profit_rule.get("good_points", 10))
        score += pts
        reasons.append(f"Profit growth is {profit_growth:.1f}%, above the good threshold (+{pts:g}).")
    elif profit_growth > float(profit_rule.get("fair", 10)):
        pts = float(profit_rule.get("fair_points", 5))
        score += pts
        reasons.append(f"Profit growth is {profit_growth:.1f}%, above the fair threshold (+{pts:g}).")
    else:
        flags.append("financial_deterioration")
        reasons.append(f"Profit growth is {profit_growth:.1f}%, below the fair threshold.")

    margin_rule = config.get("gross_margin", {})
    latest_margin = latest.get("grossprofit_margin")
    previous_margin = previous.get("grossprofit_margin") if previous is not None else None
    metrics["grossprofit_margin"] = None if is_missing(latest_margin) else float(latest_margin)
    metrics["previous_grossprofit_margin"] = None if is_missing(previous_margin) else float(previous_margin)
    if is_missing(latest_margin) or is_missing(previous_margin):
        reasons.append("Gross margin comparison is unavailable.")
    else:
        delta = float(latest_margin) - float(previous_margin)
        metrics["gross_margin_delta_pp"] = delta
        if delta >= 0:
            pts = float(margin_rule.get("improve_points", 8))
            score += pts
            reasons.append(f"Gross margin is stable or improving ({delta:+.1f} pp) (+{pts:g}).")
        elif delta >= -float(margin_rule.get("mild_decline_pp", 2)):
            pts = float(margin_rule.get("mild_decline_points", 4))
            score += pts
            reasons.append(f"Gross margin decline is mild ({delta:+.1f} pp) (+{pts:g}).")
        else:
            flags.extend(["margin_deterioration", "financial_deterioration"])
            reasons.append(f"Gross margin deteriorated by {delta:+.1f} pp.")

    cash_rule = config.get("cashflow", {})
    ocfps = latest.get("ocfps")
    operating_cashflow = latest_stmt.get("operating_cashflow") if latest_stmt is not None else None
    net_profit = latest_stmt.get("net_profit") if latest_stmt is not None else None
    metrics["ocfps"] = None if is_missing(ocfps) else float(ocfps)
    metrics["operating_cashflow"] = None if is_missing(operating_cashflow) else float(operating_cashflow)
    if not is_missing(operating_cashflow) and not is_missing(ocfps) and float(operating_cashflow) > 0 and float(ocfps) > 0:
        pts = float(cash_rule.get("positive_points", 7))
        score += pts
        reasons.append(f"Operating cash flow and OCF per share are positive (+{pts:g}).")
    elif not is_missing(net_profit) and float(net_profit) > 0 and not is_missing(operating_cashflow) and float(operating_cashflow) < 0:
        flags.extend(["cashflow_warning", "financial_deterioration"])
        reasons.append("Net profit is positive while operating cash flow is negative.")
    elif not is_missing(ocfps) and float(ocfps) > 0 and is_missing(operating_cashflow):
        pts = float(cash_rule.get("positive_points", 7))
        score += pts
        reasons.append(f"OCF per share is positive; statement cashflow is unavailable (+{pts:g}).")
    else:
        reasons.append("Operating cash flow confirmation is unavailable or weak.")

    inv_rule = config.get("inventory_receivables", {})
    if latest_stmt is None or previous_stmt is None:
        pts = float(inv_rule.get("neutral_missing_points", 2))
        score += pts
        reasons.append(f"Inventory and receivables comparison is missing, assigning neutral partial score (+{pts:g}).")
    else:
        inventory_growth = _growth(latest_stmt.get("inventory"), previous_stmt.get("inventory"))
        ar_growth = _growth(latest_stmt.get("accounts_receivable"), previous_stmt.get("accounts_receivable"))
        statement_revenue_growth = _growth(latest_stmt.get("revenue"), previous_stmt.get("revenue"))
        revenue_anchor = rev_growth if rev_growth is not None else statement_revenue_growth
        metrics["inventory_growth_percent"] = inventory_growth
        metrics["accounts_receivable_growth_percent"] = ar_growth
        if revenue_anchor is None or inventory_growth is None or ar_growth is None:
            pts = float(inv_rule.get("neutral_missing_points", 2))
            score += pts
            reasons.append(f"Inventory/receivables growth data is incomplete, assigning neutral partial score (+{pts:g}).")
        else:
            allowed = max(float(revenue_anchor), 0) * float(inv_rule.get("max_growth_multiple", 1.5))
            if inventory_growth <= allowed and ar_growth <= allowed:
                pts = float(inv_rule.get("points", 5))
                score += pts
                reasons.append(f"Inventory and receivables growth are within discipline threshold (+{pts:g}).")
            else:
                flags.append("inventory_receivables_warning")
                reasons.append("Inventory or receivables growth is more than 1.5x revenue growth.")

    return ScoreResult(min(score, float(config.get("max_score", 40))), reasons, sorted(set(flags)), metrics)
