from __future__ import annotations

import math
from collections.abc import Iterable
from typing import Any

import pandas as pd
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session


def clean_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def clean_record(record: dict[str, Any], allowed_columns: set[str]) -> dict[str, Any]:
    return {key: clean_value(value) for key, value in record.items() if key in allowed_columns}


def upsert_dataframe(session: Session, model: type, df: pd.DataFrame, unique_columns: Iterable[str]) -> int:
    """SQLite upsert for a pandas DataFrame into a SQLAlchemy ORM model table."""
    if df.empty:
        return 0
    table = model.__table__
    allowed = {col.name for col in table.columns if col.name != "id"}
    records = [clean_record(row, allowed) for row in df.to_dict("records")]
    records = [record for record in records if record]
    if not records:
        return 0
    stmt = insert(table).values(records)
    update_cols = {
        col.name: getattr(stmt.excluded, col.name)
        for col in table.columns
        if col.name not in {"id", *unique_columns}
    }
    stmt = stmt.on_conflict_do_update(index_elements=list(unique_columns), set_=update_cols)
    session.execute(stmt)
    return len(records)


def upsert_one(session: Session, model: type, record: dict[str, Any], unique_columns: Iterable[str]) -> None:
    table = model.__table__
    allowed = {col.name for col in table.columns if col.name != "id"}
    cleaned = clean_record(record, allowed)
    stmt = insert(table).values(cleaned)
    update_cols = {
        col.name: getattr(stmt.excluded, col.name)
        for col in table.columns
        if col.name not in {"id", *unique_columns}
    }
    stmt = stmt.on_conflict_do_update(index_elements=list(unique_columns), set_=update_cols)
    session.execute(stmt)
