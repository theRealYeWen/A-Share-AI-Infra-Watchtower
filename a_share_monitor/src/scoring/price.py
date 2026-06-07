from __future__ import annotations

import pandas as pd

from src.scoring.types import ScoreResult, is_missing


def add_price_indicators(prices: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Add moving averages, 52-week high, and distance metrics."""
    if prices.empty:
        return prices.copy()
    df = prices.sort_values("trade_date").copy()
    for window in config.get("ma_windows", [20, 60, 120]):
        df[f"ma{window}"] = df["close"].rolling(window=window, min_periods=max(5, window // 2)).mean()
    high_window = int(config.get("high_window_days", 252))
    df["high_52w"] = df["high"].rolling(window=high_window, min_periods=60).max()
    df["drawdown_from_52w_high"] = (df["high_52w"] - df["close"]) / df["high_52w"]
    for window in config.get("ma_windows", [20, 60, 120]):
        df[f"distance_to_ma{window}"] = (df["close"] - df[f"ma{window}"]) / df[f"ma{window}"]
    return df


def score_price(prices: pd.DataFrame, config: dict) -> ScoreResult:
    """Score price level using moving-average entry zones and volume behavior."""
    if prices.empty or len(prices) < 60:
        return ScoreResult(
            score=0,
            reasons=["Not enough price history is available."],
            risk_flags=["insufficient_data"],
            insufficient_data=True,
        )

    df = add_price_indicators(prices, config)
    latest = df.iloc[-1]
    reasons: list[str] = []
    flags: list[str] = []
    metrics: dict[str, float | None] = {}
    score = 0.0

    close = latest.get("close")
    ma120 = latest.get("ma120")
    ma60_dist = latest.get("distance_to_ma60")
    drawdown = latest.get("drawdown_from_52w_high")
    metrics.update(
        {
            "close": None if is_missing(close) else float(close),
            "ma20": None if is_missing(latest.get("ma20")) else float(latest.get("ma20")),
            "ma60": None if is_missing(latest.get("ma60")) else float(latest.get("ma60")),
            "ma120": None if is_missing(ma120) else float(ma120),
            "distance_to_ma60": None if is_missing(ma60_dist) else float(ma60_dist),
            "drawdown_from_52w_high": None if is_missing(drawdown) else float(drawdown),
        }
    )

    if not is_missing(close) and not is_missing(ma120) and float(close) > float(ma120):
        pts = float(config.get("long_trend_points", 5))
        score += pts
        reasons.append(f"Close is above MA120, confirming long-term trend (+{pts:g}).")
    else:
        reasons.append("Close is not above MA120 or MA120 is unavailable.")

    zone = config.get("entry_zone", {})
    if is_missing(ma60_dist):
        reasons.append("Distance to MA60 is unavailable.")
    else:
        dist = float(ma60_dist)
        if float(zone.get("lower", -0.05)) <= dist <= float(zone.get("upper", 0.08)):
            pts = float(zone.get("points", 10))
            score += pts
            reasons.append(f"Price is in the MA60 entry zone ({dist:.1%}) (+{pts:g}).")
        elif float(zone.get("deep_pullback_lower", -0.10)) <= dist < float(zone.get("deep_pullback_upper", -0.05)):
            pts = float(zone.get("deep_pullback_points", 5))
            score += pts
            reasons.append(f"Price is below MA60 but within deep-pullback tolerance ({dist:.1%}) (+{pts:g}).")
        elif float(zone.get("upper", 0.08)) < dist <= float(zone.get("extended_upper", 0.15)):
            pts = float(zone.get("extended_points", 3))
            score += pts
            reasons.append(f"Price is extended above MA60 ({dist:.1%}) but not overheated (+{pts:g}).")
        elif dist > float(zone.get("extended_upper", 0.15)):
            flags.append("price_overheated")
            reasons.append(f"Price is {dist:.1%} above MA60, triggering overheated risk.")
        else:
            reasons.append(f"Price is {dist:.1%} away from MA60, outside preferred entry zones.")

    pullback = config.get("pullback", {})
    if is_missing(drawdown):
        reasons.append("52-week drawdown is unavailable.")
    else:
        dd = float(drawdown)
        if float(pullback.get("ideal_lower", 0.15)) <= dd <= float(pullback.get("ideal_upper", 0.30)):
            pts = float(pullback.get("ideal_points", 10))
            score += pts
            reasons.append(f"Pullback from 52-week high is in the ideal range ({dd:.1%}) (+{pts:g}).")
        elif float(pullback.get("shallow_lower", 0.08)) <= dd < float(pullback.get("shallow_upper", 0.15)):
            pts = float(pullback.get("shallow_points", 5))
            score += pts
            reasons.append(f"Pullback from 52-week high is shallow but usable ({dd:.1%}) (+{pts:g}).")
        else:
            reasons.append(f"Pullback from 52-week high is {dd:.1%}.")
        if dd < float(pullback.get("chasing_drawdown", 0.05)) and not is_missing(ma60_dist) and float(ma60_dist) > float(zone.get("upper", 0.08)):
            flags.append("chasing_risk")
            reasons.append("Price is near the 52-week high and extended above MA60.")

    vol_rule = config.get("volume", {})
    baseline_days = int(vol_rule.get("baseline_days", 20))
    recent_days = int(vol_rule.get("recent_days", 5))
    if len(df) >= baseline_days + recent_days and "vol" in df:
        recent = df.tail(recent_days)
        previous = df.iloc[-(baseline_days + recent_days) : -recent_days]
        recent_vol = recent["vol"].mean()
        previous_vol = previous["vol"].mean()
        metrics["recent_5d_avg_vol"] = float(recent_vol)
        metrics["previous_20d_avg_vol"] = float(previous_vol)
        recent_price_change = float(recent["close"].iloc[-1] - recent["close"].iloc[0])
        recent_high = df.iloc[-(baseline_days + recent_days) : -recent_days]["high"].max()
        if recent_price_change < 0 and recent_vol < previous_vol:
            pts = float(vol_rule.get("pullback_points", 5))
            score += pts
            reasons.append(f"Pullback volume is lighter than the previous {baseline_days}-day average (+{pts:g}).")
        elif float(close) > float(recent_high) and recent_vol > float(vol_rule.get("breakout_multiplier", 1.5)) * previous_vol:
            pts = float(vol_rule.get("breakout_points", 5))
            score += pts
            reasons.append(f"Breakout volume is above {vol_rule.get('breakout_multiplier', 1.5)}x baseline (+{pts:g}).")
        else:
            reasons.append("Volume behavior does not add points.")
    else:
        reasons.append("Volume history is insufficient for volume behavior scoring.")

    return ScoreResult(min(score, float(config.get("max_score", 30))), reasons, sorted(set(flags)), metrics)
