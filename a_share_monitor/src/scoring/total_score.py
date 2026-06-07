from __future__ import annotations

from typing import Any

from src.scoring.types import ScoreResult


def classify_signal(total_score: float, risk_flags: list[str], insufficient_data: bool, config: dict) -> str:
    signals = config.get("signals", {})
    buy_threshold = float(signals.get("buy_candidate", 80))
    watch_threshold = float(signals.get("watch_closely", 70))
    tracking_threshold = float(signals.get("tracking_only", 60))

    if insufficient_data:
        return "INSUFFICIENT_DATA" if total_score < tracking_threshold else "WATCH_CLOSELY"
    if total_score >= buy_threshold:
        if "price_overheated" in risk_flags:
            return "WATCH_CLOSELY"
        if "financial_deterioration" in risk_flags:
            return "WATCH_CLOSELY"
        return "BUY_CANDIDATE"
    if total_score >= watch_threshold:
        return "WATCH_CLOSELY"
    if total_score >= tracking_threshold:
        return "TRACKING_ONLY"
    return "DO_NOT_BUY"


def guidance_label(signal: str, risk_flags: list[str], total_score: float, financial_score: float) -> str:
    if "price_overheated" in risk_flags or "chasing_risk" in risk_flags:
        return "Do not chase"
    if "financial_deterioration" in risk_flags or financial_score < 20:
        return "Review thesis"
    if signal == "BUY_CANDIDATE":
        return "First tranche allowed"
    if signal in {"WATCH_CLOSELY", "TRACKING_ONLY", "INSUFFICIENT_DATA"}:
        return "Watch only" if total_score >= 60 else "Wait for financial confirmation"
    return "Wait for financial confirmation"


def combine_scores(
    valuation: ScoreResult,
    price: ScoreResult,
    financial: ScoreResult,
    config: dict,
) -> dict[str, Any]:
    risk_flags = sorted(set(valuation.risk_flags + price.risk_flags + financial.risk_flags))
    insufficient = valuation.insufficient_data or price.insufficient_data or financial.insufficient_data
    total = float(valuation.score + price.score + financial.score)
    signal = classify_signal(total, risk_flags, insufficient, config)
    guidance = guidance_label(signal, risk_flags, total, financial.score)
    return {
        "valuation_score": valuation.score,
        "price_score": price.score,
        "financial_score": financial.score,
        "total_score": total,
        "signal": signal,
        "guidance_label": guidance,
        "risk_flags": risk_flags,
        "insufficient_data": insufficient,
        "components": {
            "valuation": valuation.as_dict(),
            "price": price.as_dict(),
            "financial": financial.as_dict(),
        },
        "top_reasons": (valuation.reasons + price.reasons + financial.reasons)[:3],
    }
