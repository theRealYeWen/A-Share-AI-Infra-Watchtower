from __future__ import annotations

from datetime import date, datetime, timedelta


def today_yyyymmdd() -> str:
    return date.today().strftime("%Y%m%d")


def days_ago_yyyymmdd(days: int) -> str:
    return (date.today() - timedelta(days=days)).strftime("%Y%m%d")


def parse_yyyymmdd(value: str) -> date:
    return datetime.strptime(value, "%Y%m%d").date()


def compact_date(value: date | datetime | str) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y%m%d")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    return value.replace("-", "")
