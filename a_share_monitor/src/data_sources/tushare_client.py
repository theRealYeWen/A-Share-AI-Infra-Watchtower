from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from src.config import load_env
from src.models.db import upsert_one
from src.models.schema import RawApiResponse

LOGGER = logging.getLogger(__name__)


class TusharePermissionError(RuntimeError):
    pass


class TushareClient:
    """Small Tushare Pro wrapper with retry, rate limiting, and raw response caching."""

    def __init__(self, session: Session | None = None, token: str | None = None, min_interval_seconds: float = 0.25):
        load_env()
        self.session = session
        self.token = token or os.getenv("TUSHARE_TOKEN")
        self.min_interval_seconds = min_interval_seconds
        self._last_call_at = 0.0
        if not self.token:
            raise ValueError("TUSHARE_TOKEN is not configured. Add it to .env or environment variables.")
        try:
            import tushare as ts
        except ImportError as exc:
            raise ImportError("tushare is not installed. Run pip install -r requirements.txt.") from exc
        ts.set_token(self.token)
        self.pro = ts.pro_api()

    def _cache_key(self, endpoint: str, kwargs: dict[str, Any]) -> str:
        material = json.dumps({"endpoint": endpoint, "kwargs": kwargs}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _remember(self, endpoint: str, kwargs: dict[str, Any], df: pd.DataFrame | None, error: str | None = None) -> None:
        if self.session is None:
            return
        payload = "[]" if df is None else df.to_json(orient="records", force_ascii=False)
        upsert_one(
            self.session,
            RawApiResponse,
            {
                "source": "tushare",
                "endpoint": endpoint,
                "cache_key": self._cache_key(endpoint, kwargs),
                "payload_json": payload,
                "error": error,
            },
            ["source", "endpoint", "cache_key"],
        )

    def _rate_limit(self) -> None:
        elapsed = time.time() - self._last_call_at
        if elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)
        self._last_call_at = time.time()

    def call(self, endpoint: str, retries: int = 3, **kwargs: Any) -> pd.DataFrame:
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                self._rate_limit()
                func = getattr(self.pro, endpoint)
                df = func(**kwargs)
                if df is None:
                    df = pd.DataFrame()
                self._remember(endpoint, kwargs, df)
                return df
            except Exception as exc:  # Tushare raises generic exceptions for quota and permission failures.
                last_error = exc
                message = str(exc)
                LOGGER.warning("Tushare %s failed on attempt %s/%s: %s", endpoint, attempt, retries, message)
                if any(token in message.lower() for token in ("permission", "权限", "积分", "抱歉")):
                    self._remember(endpoint, kwargs, None, message)
                    raise TusharePermissionError(message) from exc
                time.sleep(min(2 * attempt, 8))
        message = str(last_error) if last_error else "unknown Tushare error"
        self._remember(endpoint, kwargs, None, message)
        raise RuntimeError(f"Tushare {endpoint} failed after {retries} attempts: {message}")

    def stock_basic(self) -> pd.DataFrame:
        return self.call("stock_basic", exchange="", list_status="L", fields="ts_code,name,industry,market")

    def daily(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = "ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount"
        return self.call("daily", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)

    def daily_basic(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = (
            "ts_code,trade_date,close,turnover_rate,turnover_rate_f,volume_ratio,"
            "pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,total_mv,circ_mv"
        )
        return self.call("daily_basic", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)

    def fina_indicator(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = (
            "ts_code,ann_date,end_date,eps,dt_eps,revenue_ps,grossprofit_margin,netprofit_margin,"
            "roe,roa,current_ratio,quick_ratio,ar_turn,inv_turn,assets_turn,ocfps,yoy_sales,"
            "yoy_net_profit,q_sales_yoy,q_netprofit_yoy"
        )
        return self.call("fina_indicator", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)

    def income(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = "ts_code,ann_date,end_date,revenue,operate_profit,n_income,n_income_attr_p"
        return self.call("income", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)

    def balancesheet(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = "ts_code,ann_date,end_date,inventories,accounts_receiv,total_assets,total_liab"
        return self.call("balancesheet", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)

    def cashflow(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        fields = "ts_code,ann_date,end_date,n_cashflow_act"
        return self.call("cashflow", ts_code=ts_code, start_date=start_date, end_date=end_date, fields=fields)
