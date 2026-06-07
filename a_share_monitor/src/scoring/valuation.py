from __future__ import annotations

import pandas as pd

from src.scoring.types import ScoreResult, is_missing


def _latest_growth(financial_row: pd.Series | None) -> float | None:
    if financial_row is None:
        return None
    for col in ("q_netprofit_yoy", "yoy_net_profit"):
        value = financial_row.get(col)
        if not is_missing(value):
            return float(value)
    return None


def score_valuation(
    valuation_history: pd.DataFrame,
    latest_financial: pd.Series | None,
    config: dict,
) -> ScoreResult:
    """Score current valuation against the stock's own history."""
    if valuation_history.empty:
        return ScoreResult(
            score=0,
            reasons=["No valuation history is available."],
            risk_flags=["insufficient_data"],
            insufficient_data=True,
        )

    history = valuation_history.sort_values("trade_date").tail(int(config.get("target_history_days", 756)))
    latest = history.iloc[-1]
    min_days = int(config.get("min_history_days", 252))
    insufficient = len(history) < min_days
    reasons: list[str] = []
    flags: list[str] = []
    metrics: dict[str, float | None] = {"history_days": float(len(history))}
    score = 0.0

    if insufficient:
        flags.append("insufficient_data")
        reasons.append(f"Valuation history has {len(history)} trading days, below the {min_days}-day minimum.")

    checks = [
        ("pe_ttm", "PE-TTM", config.get("pe_ttm", {})),
        ("pb", "PB", config.get("pb", {})),
        ("ps_ttm", "PS-TTM", config.get("ps_ttm", {})),
    ]
    for col, label, rule in checks:
        current = latest.get(col)
        valid_series = history[col].dropna() if col in history else pd.Series(dtype=float)
        if col == "pe_ttm":
            valid_series = valid_series[valid_series > 0]
        if is_missing(current) or valid_series.empty:
            reasons.append(f"{label} is missing or has no valid history.")
            metrics[col] = None
            continue
        current = float(current)
        metrics[col] = current
        if col == "pe_ttm" and current <= 0:
            flags.append("valuation_extreme")
            reasons.append("PE-TTM is non-positive, so it is not treated as cheap.")
            continue
        p60 = float(valid_series.quantile(0.6))
        p80 = float(valid_series.quantile(0.8))
        metrics[f"{col}_p60"] = p60
        metrics[f"{col}_p80"] = p80
        if current <= p60:
            pts = float(rule.get("p60_points", 0))
            score += pts
            reasons.append(f"{label} is at or below its 60th historical percentile (+{pts:g}).")
        elif current <= p80:
            pts = float(rule.get("p80_points", 0))
            score += pts
            reasons.append(f"{label} is at or below its 80th historical percentile (+{pts:g}).")
        else:
            if col == "pe_ttm":
                flags.append("valuation_extreme")
            reasons.append(f"{label} is above its 80th historical percentile.")

    growth_rule = config.get("growth_adjusted", {})
    pe_ttm = latest.get("pe_ttm")
    growth = _latest_growth(latest_financial)
    metrics["profit_growth_percent"] = growth
    if is_missing(pe_ttm) or float(pe_ttm) <= 0:
        reasons.append("Growth-adjusted valuation skipped because PE-TTM is missing or non-positive.")
    elif growth is None:
        reasons.append("Growth-adjusted valuation skipped because profit growth is missing.")
    elif growth <= 0:
        flags.append("financial_deterioration")
        reasons.append("Profit growth is negative, so growth-adjusted valuation gets no points.")
    else:
        peg_like = float(pe_ttm) / float(growth)
        metrics["peg_like"] = peg_like
        if peg_like < float(growth_rule.get("good_ratio", 1.2)):
            pts = float(growth_rule.get("good_points", 10))
            score += pts
            reasons.append(f"PE-TTM to profit growth ratio is {peg_like:.2f}, inside the good range (+{pts:g}).")
        elif peg_like < float(growth_rule.get("fair_ratio", 1.8)):
            pts = float(growth_rule.get("fair_points", 5))
            score += pts
            reasons.append(f"PE-TTM to profit growth ratio is {peg_like:.2f}, inside the fair range (+{pts:g}).")
        else:
            reasons.append(f"PE-TTM to profit growth ratio is {peg_like:.2f}, above the fair range.")

    max_score = float(config.get("max_score", 30))
    return ScoreResult(min(score, max_score), reasons, sorted(set(flags)), metrics, insufficient)
