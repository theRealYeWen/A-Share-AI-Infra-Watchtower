from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from src.utils.paths import DATABASE_PATH, DATA_DIR


class Base(DeclarativeBase):
    pass


class Stock(Base):
    __tablename__ = "stocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    industry: Mapped[str | None] = mapped_column(String(128), nullable=True)
    market: Mapped[str | None] = mapped_column(String(32), nullable=True)
    thesis_tag: Mapped[str | None] = mapped_column(String(128), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class DailyPrice(Base):
    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("ts_code", "trade_date", name="uq_daily_price"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    trade_date: Mapped[str] = mapped_column(String(8), index=True)
    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float | None] = mapped_column(Float)
    pre_close: Mapped[float | None] = mapped_column(Float)
    change: Mapped[float | None] = mapped_column(Float)
    pct_chg: Mapped[float | None] = mapped_column(Float)
    vol: Mapped[float | None] = mapped_column(Float)
    amount: Mapped[float | None] = mapped_column(Float)


class DailyValuation(Base):
    __tablename__ = "daily_valuation"
    __table_args__ = (UniqueConstraint("ts_code", "trade_date", name="uq_daily_valuation"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    trade_date: Mapped[str] = mapped_column(String(8), index=True)
    close: Mapped[float | None] = mapped_column(Float)
    pe: Mapped[float | None] = mapped_column(Float)
    pe_ttm: Mapped[float | None] = mapped_column(Float)
    pb: Mapped[float | None] = mapped_column(Float)
    ps: Mapped[float | None] = mapped_column(Float)
    ps_ttm: Mapped[float | None] = mapped_column(Float)
    total_mv: Mapped[float | None] = mapped_column(Float)
    circ_mv: Mapped[float | None] = mapped_column(Float)
    turnover_rate: Mapped[float | None] = mapped_column(Float)
    volume_ratio: Mapped[float | None] = mapped_column(Float)


class FinancialIndicator(Base):
    __tablename__ = "financial_indicators"
    __table_args__ = (UniqueConstraint("ts_code", "end_date", "ann_date", name="uq_fin_indicator"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    ann_date: Mapped[str | None] = mapped_column(String(8), index=True)
    end_date: Mapped[str] = mapped_column(String(8), index=True)
    eps: Mapped[float | None] = mapped_column(Float)
    dt_eps: Mapped[float | None] = mapped_column(Float)
    grossprofit_margin: Mapped[float | None] = mapped_column(Float)
    netprofit_margin: Mapped[float | None] = mapped_column(Float)
    roe: Mapped[float | None] = mapped_column(Float)
    roa: Mapped[float | None] = mapped_column(Float)
    current_ratio: Mapped[float | None] = mapped_column(Float)
    quick_ratio: Mapped[float | None] = mapped_column(Float)
    ocfps: Mapped[float | None] = mapped_column(Float)
    yoy_sales: Mapped[float | None] = mapped_column(Float)
    yoy_net_profit: Mapped[float | None] = mapped_column(Float)
    q_sales_yoy: Mapped[float | None] = mapped_column(Float)
    q_netprofit_yoy: Mapped[float | None] = mapped_column(Float)
    ar_turn: Mapped[float | None] = mapped_column(Float)
    inv_turn: Mapped[float | None] = mapped_column(Float)
    assets_turn: Mapped[float | None] = mapped_column(Float)


class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    __table_args__ = (UniqueConstraint("ts_code", "end_date", "ann_date", name="uq_fin_statement"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    ann_date: Mapped[str | None] = mapped_column(String(8), index=True)
    end_date: Mapped[str] = mapped_column(String(8), index=True)
    revenue: Mapped[float | None] = mapped_column(Float)
    operating_profit: Mapped[float | None] = mapped_column(Float)
    net_profit: Mapped[float | None] = mapped_column(Float)
    deducted_net_profit: Mapped[float | None] = mapped_column(Float)
    operating_cashflow: Mapped[float | None] = mapped_column(Float)
    inventory: Mapped[float | None] = mapped_column(Float)
    accounts_receivable: Mapped[float | None] = mapped_column(Float)
    total_assets: Mapped[float | None] = mapped_column(Float)
    total_liabilities: Mapped[float | None] = mapped_column(Float)


class Score(Base):
    __tablename__ = "scores"
    __table_args__ = (UniqueConstraint("ts_code", "trade_date", name="uq_score"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    trade_date: Mapped[str] = mapped_column(String(8), index=True)
    valuation_score: Mapped[float] = mapped_column(Float, default=0)
    price_score: Mapped[float] = mapped_column(Float, default=0)
    financial_score: Mapped[float] = mapped_column(Float, default=0)
    total_score: Mapped[float] = mapped_column(Float, default=0)
    signal: Mapped[str] = mapped_column(String(32), index=True)
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    alert_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    message: Mapped[str] = mapped_column(Text)
    score_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)


class RawApiResponse(Base):
    __tablename__ = "raw_api_responses"
    __table_args__ = (UniqueConstraint("source", "endpoint", "cache_key", name="uq_raw_api_response"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    endpoint: Mapped[str] = mapped_column(String(64), index=True)
    cache_key: Mapped[str] = mapped_column(String(256), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    payload_json: Mapped[str] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


def get_engine(db_path: str | None = None):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = db_path or str(DATABASE_PATH)
    return create_engine(f"sqlite:///{path}", future=True)


def create_session_factory(db_path: str | None = None) -> sessionmaker:
    return sessionmaker(bind=get_engine(db_path), autoflush=False, expire_on_commit=False, future=True)


SessionLocal = create_session_factory()


def init_db(db_path: str | None = None) -> None:
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
