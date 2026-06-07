from __future__ import annotations

from typing import Any

import pandas as pd


LANGUAGE_OPTIONS = {"English": "en", "中文": "zh"}


TRANSLATIONS: dict[str, dict[str, str]] = {
    "app_title": {"en": "A-Share AI Infra Watchtower", "zh": "A股算力基建观察哨"},
    "app_caption": {
        "en": "Objective valuation, price-level, and financial-statement checklist. No order execution.",
        "zh": "基于估值、价格位置和财务报表的客观检查清单。不执行交易。",
    },
    "language": {"en": "Language", "zh": "语言"},
    "page": {"en": "Page", "zh": "页面"},
    "page_overview": {"en": "Overview", "zh": "总览"},
    "page_stock_detail": {"en": "Stock Detail", "zh": "个股详情"},
    "page_alerts": {"en": "Alerts", "zh": "提醒"},
    "page_config": {"en": "Config", "zh": "配置"},
    "permission_warning": {
        "en": "Some Tushare endpoints returned permission or quota warnings. Financial scoring may be incomplete until access is available.",
        "zh": "部分Tushare接口返回权限或频率限制提醒。在接口可用前，财务评分可能不完整。",
    },
    "latest_api_warnings": {"en": "Latest API warnings", "zh": "最新API提醒"},
    "no_watchlist_data": {
        "en": "No watchlist data yet. Run `python -m src.jobs.run_all` after configuring Tushare.",
        "zh": "暂无观察池数据。配置Tushare后运行 `python -m src.jobs.run_all`。",
    },
    "no_stocks_loaded": {
        "en": "No stocks loaded. Run `python -m src.jobs.init_db`.",
        "zh": "尚未加载股票列表。请运行 `python -m src.jobs.init_db`。",
    },
    "stock": {"en": "Stock", "zh": "股票"},
    "total": {"en": "Total", "zh": "总分"},
    "valuation": {"en": "Valuation", "zh": "估值"},
    "price": {"en": "Price", "zh": "价格"},
    "financial": {"en": "Financial", "zh": "财务"},
    "action": {"en": "Action", "zh": "操作标签"},
    "watch_only": {"en": "Watch only", "zh": "仅观察"},
    "risk_flags": {"en": "Risk flags", "zh": "风险标记"},
    "current_signal_explanation": {"en": "Current signal explanation", "zh": "当前信号解释"},
    "no_score": {"en": "No score has been computed for this stock.", "zh": "该股票尚未计算评分。"},
    "price_chart_title": {"en": "Price and Moving Averages", "zh": "价格与移动均线"},
    "trade_date": {"en": "Trade date", "zh": "交易日期"},
    "valuation_history": {"en": "Valuation History", "zh": "估值历史"},
    "financial_trend": {"en": "Financial Indicator Trend", "zh": "财务指标趋势"},
    "recent_alerts": {"en": "Recent Alerts", "zh": "近期提醒"},
    "severity": {"en": "Severity", "zh": "级别"},
    "status": {"en": "Status", "zh": "状态"},
    "all": {"en": "All", "zh": "全部"},
    "active": {"en": "Active", "zh": "未确认"},
    "acknowledged": {"en": "Acknowledged", "zh": "已确认"},
    "no_alerts": {"en": "No alerts match the selected filters.", "zh": "没有符合筛选条件的提醒。"},
    "config_caption": {
        "en": "Configuration is loaded from YAML. Edit the files below, then rerun the relevant job or refresh the dashboard.",
        "zh": "配置从YAML加载。修改以下文件后，请重新运行相关任务或刷新看板。",
    },
    "watchlist": {"en": "Watchlist", "zh": "观察池"},
    "scoring": {"en": "Scoring", "zh": "评分"},
}


VALUE_TRANSLATIONS: dict[str, dict[str, str]] = {
    "BUY_CANDIDATE": {"en": "BUY_CANDIDATE", "zh": "买入候选"},
    "WATCH_CLOSELY": {"en": "WATCH_CLOSELY", "zh": "密切观察"},
    "TRACKING_ONLY": {"en": "TRACKING_ONLY", "zh": "仅跟踪"},
    "DO_NOT_BUY": {"en": "DO_NOT_BUY", "zh": "不买入"},
    "INSUFFICIENT_DATA": {"en": "INSUFFICIENT_DATA", "zh": "数据不足"},
    "NO_SCORE": {"en": "NO_SCORE", "zh": "未评分"},
    "First tranche allowed": {"en": "First tranche allowed", "zh": "允许第一笔仓位候选"},
    "Watch only": {"en": "Watch only", "zh": "仅观察"},
    "Do not chase": {"en": "Do not chase", "zh": "不要追高"},
    "Wait for financial confirmation": {"en": "Wait for financial confirmation", "zh": "等待财务确认"},
    "Review thesis": {"en": "Review thesis", "zh": "复核投资逻辑"},
    "price_overheated": {"en": "price_overheated", "zh": "价格过热"},
    "valuation_extreme": {"en": "valuation_extreme", "zh": "估值极端"},
    "financial_deterioration": {"en": "financial_deterioration", "zh": "财务恶化"},
    "cashflow_warning": {"en": "cashflow_warning", "zh": "现金流警告"},
    "inventory_receivables_warning": {"en": "inventory_receivables_warning", "zh": "存货/应收警告"},
    "margin_deterioration": {"en": "margin_deterioration", "zh": "毛利率恶化"},
    "chasing_risk": {"en": "chasing_risk", "zh": "追高风险"},
    "insufficient_data": {"en": "insufficient_data", "zh": "数据不足"},
    "high": {"en": "high", "zh": "高"},
    "medium": {"en": "medium", "zh": "中"},
    "low": {"en": "low", "zh": "低"},
    "high_speed_pcb_optical_interconnect": {
        "en": "High-speed PCB / optical interconnect",
        "zh": "高速PCB / 光互连",
    },
    "liquid_cooling": {"en": "Liquid cooling", "zh": "液冷"},
    "high_speed_pcb": {"en": "High-speed PCB", "zh": "高速PCB"},
    "optical_electronics_laser": {"en": "Optoelectronics / laser", "zh": "光电子 / 激光"},
    "optical_fiber_communication": {"en": "Optical fiber communication", "zh": "光纤通信"},
    "optical_communication_power_infrastructure": {
        "en": "Optical communication / power infrastructure",
        "zh": "光通信 / 电力基础设施",
    },
    "network_equipment_ai_server": {
        "en": "Network equipment / AI server",
        "zh": "网络设备 / AI服务器",
    },
    "network_equipment_server": {"en": "Network equipment / server", "zh": "网络设备 / 服务器"},
    "ai_server_manufacturing": {"en": "AI server manufacturing", "zh": "AI服务器制造"},
}


COLUMN_TRANSLATIONS: dict[str, dict[str, str]] = {
    "ts_code": {"en": "ts_code", "zh": "股票代码"},
    "name": {"en": "name", "zh": "名称"},
    "thesis_tag": {"en": "thesis_tag", "zh": "逻辑标签"},
    "latest_close": {"en": "latest_close", "zh": "最新收盘"},
    "daily_change_pct": {"en": "daily_change_pct", "zh": "日涨跌幅"},
    "valuation_score": {"en": "valuation_score", "zh": "估值分"},
    "price_score": {"en": "price_score", "zh": "价格分"},
    "financial_score": {"en": "financial_score", "zh": "财务分"},
    "total_score": {"en": "total_score", "zh": "总分"},
    "signal": {"en": "signal", "zh": "信号"},
    "risk_flags": {"en": "risk_flags", "zh": "风险标记"},
    "action_label": {"en": "action_label", "zh": "操作标签"},
    "last_update": {"en": "last_update", "zh": "最后更新"},
    "created_at": {"en": "created_at", "zh": "创建时间"},
    "type": {"en": "type", "zh": "类型"},
    "severity": {"en": "severity", "zh": "级别"},
    "message": {"en": "message", "zh": "消息"},
    "acknowledged": {"en": "acknowledged", "zh": "已确认"},
}


def tr(key: str, lang: str) -> str:
    return TRANSLATIONS.get(key, {}).get(lang, key)


def translate_value(value: Any, lang: str) -> Any:
    if not isinstance(value, str):
        return value
    return VALUE_TRANSLATIONS.get(value, {}).get(lang, value)


def translate_flags(flags: list[str], lang: str) -> str:
    return ", ".join(str(translate_value(flag, lang)) for flag in flags)


def translate_dataframe(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    if df.empty:
        return df
    renamed = df.copy()
    for column in ("signal", "action_label", "severity", "thesis_tag"):
        if column in renamed:
            renamed[column] = renamed[column].map(lambda value: translate_value(value, lang))
    if "risk_flags" in renamed:
        renamed["risk_flags"] = renamed["risk_flags"].map(
            lambda value: ", ".join(
                str(translate_value(flag.strip(), lang))
                for flag in str(value).split(",")
                if flag.strip()
            )
        )
    return renamed.rename(columns={col: COLUMN_TRANSLATIONS.get(col, {}).get(lang, col) for col in renamed.columns})
