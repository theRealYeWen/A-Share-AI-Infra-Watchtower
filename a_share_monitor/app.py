from __future__ import annotations

import streamlit as st

from src.dashboard.i18n import LANGUAGE_OPTIONS, tr
from src.dashboard.views import alerts_page, config_page, overview_page, stock_detail_page
from src.models.schema import init_db


def main() -> None:
    st.set_page_config(page_title="A-Share AI Infra Watchtower", layout="wide")
    init_db()
    selected_language = st.sidebar.radio(
        "Language / 语言",
        list(LANGUAGE_OPTIONS.keys()),
        index=0,
        horizontal=True,
    )
    lang = LANGUAGE_OPTIONS[selected_language]
    st.title(tr("app_title", lang))
    st.caption(tr("app_caption", lang))
    page_keys = ["page_overview", "page_stock_detail", "page_alerts", "page_config"]
    page = st.sidebar.radio(tr("page", lang), page_keys, format_func=lambda key: tr(key, lang))
    if page == "page_overview":
        overview_page(lang)
    elif page == "page_stock_detail":
        stock_detail_page(lang)
    elif page == "page_alerts":
        alerts_page(lang)
    else:
        config_page(lang)


if __name__ == "__main__":
    main()
