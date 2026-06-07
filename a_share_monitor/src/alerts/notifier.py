from __future__ import annotations

import json
import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from sqlalchemy.orm import Session

from src.config import load_env
from src.models.db import upsert_one
from src.models.schema import Alert

LOGGER = logging.getLogger(__name__)


def create_alert(
    session: Session,
    ts_code: str,
    alert_type: str,
    severity: str,
    message: str,
    score_snapshot: dict[str, Any],
) -> None:
    alert = Alert(
        ts_code=ts_code,
        alert_type=alert_type,
        severity=severity,
        message=message,
        score_snapshot_json=json.dumps(score_snapshot, ensure_ascii=False),
        acknowledged=False,
    )
    session.add(alert)
    LOGGER.info("Alert [%s/%s] %s: %s", severity, alert_type, ts_code, message)
    send_optional_notifications(message)


def send_optional_notifications(message: str) -> None:
    load_env()
    LOGGER.info("Notification: %s", message)
    if os.getenv("SMTP_HOST") and os.getenv("SMTP_TO"):
        _send_email(message)
    if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"):
        _send_telegram(message)


def _send_email(message: str) -> None:
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM") or username
    recipient = os.getenv("SMTP_TO")
    if not host or not sender or not recipient:
        return
    email = EmailMessage()
    email["Subject"] = "A-share monitor alert"
    email["From"] = sender
    email["To"] = recipient
    email.set_content(message)
    try:
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            smtp.starttls()
            if username and password:
                smtp.login(username, password)
            smtp.send_message(email)
    except Exception as exc:
        LOGGER.warning("SMTP notification failed: %s", exc)


def _send_telegram(message: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    params = urlencode({"chat_id": chat_id, "text": message})
    try:
        urlopen(f"https://api.telegram.org/bot{token}/sendMessage?{params}", timeout=10).read()
    except Exception as exc:
        LOGGER.warning("Telegram notification failed: %s", exc)


def top_reasons(score_data: dict[str, Any], limit: int = 3) -> list[str]:
    reasons: list[str] = []
    for component in score_data.get("components", {}).values():
        reasons.extend(component.get("reasons", []))
    return reasons[:limit]


def recommended_alert_action(score_data: dict[str, Any]) -> str:
    return str(score_data.get("guidance_label") or "Watch only")


def build_alert_message(
    ts_code: str,
    name: str,
    score_data: dict[str, Any],
    previous_total: float | None,
) -> str:
    prev = "N/A" if previous_total is None else f"{previous_total:.1f}"
    reasons = "; ".join(top_reasons(score_data)) or "No reason details available."
    flags = ", ".join(score_data.get("risk_flags", [])) or "none"
    return (
        f"{ts_code} {name}: total score {score_data['total_score']:.1f} "
        f"(previous {prev}), signal {score_data['signal']}. "
        f"Reasons: {reasons}. Risk flags: {flags}. "
        f"Action label: {recommended_alert_action(score_data)}."
    )


def generate_alerts_for_score(
    session: Session,
    ts_code: str,
    name: str,
    score_data: dict[str, Any],
    previous_score: Any | None,
    previous_explanation: dict[str, Any] | None,
    config: dict,
) -> None:
    previous_total = previous_score.total_score if previous_score is not None else None
    total = float(score_data["total_score"])
    message = build_alert_message(ts_code, name, score_data, previous_total)
    flags = set(score_data.get("risk_flags", []))

    def crossed(threshold: float) -> bool:
        return total >= threshold and (previous_total is None or previous_total < threshold)

    signals = config.get("signals", {})
    if crossed(float(signals.get("buy_candidate", 80))):
        create_alert(session, ts_code, "score_cross_80", "high", message, score_data)
    elif crossed(float(signals.get("watch_closely", 70))):
        create_alert(session, ts_code, "score_cross_70", "medium", message, score_data)

    price_metrics = score_data.get("components", {}).get("price", {}).get("metrics", {})
    dist = price_metrics.get("distance_to_ma60")
    price_cfg = config.get("price", {}).get("entry_zone", {})
    if dist is not None and float(price_cfg.get("lower", -0.05)) <= float(dist) <= float(price_cfg.get("upper", 0.08)):
        create_alert(session, ts_code, "ma60_entry_zone", "medium", message, score_data)

    if "price_overheated" in flags:
        create_alert(session, ts_code, "price_overheated", "medium", message, score_data)

    previous_financial = None
    if previous_explanation:
        previous_financial = previous_explanation.get("financial_score")
    if previous_financial is not None:
        delta = abs(float(score_data["financial_score"]) - float(previous_financial))
        if delta > float(config.get("alerts", {}).get("financial_score_delta", 10)):
            create_alert(session, ts_code, "financial_score_changed", "medium", message, score_data)

    for flag in flags:
        if flag != "insufficient_data":
            create_alert(session, ts_code, f"risk_flag_{flag}", "medium", message, score_data)
