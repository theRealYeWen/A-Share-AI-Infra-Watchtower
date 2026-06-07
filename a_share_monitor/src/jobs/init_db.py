from __future__ import annotations

import logging

from src.config import load_watchlist
from src.models.db import upsert_one
from src.models.schema import SessionLocal, Stock, init_db
from src.utils.logging import setup_logging

LOGGER = logging.getLogger(__name__)


def run() -> None:
    setup_logging()
    init_db()
    watchlist = load_watchlist()
    with SessionLocal() as session:
        for item in watchlist.stocks:
            upsert_one(
                session,
                Stock,
                {
                    "ts_code": item.ts_code,
                    "name": item.name,
                    "industry": item.industry,
                    "market": item.market,
                    "thesis_tag": item.thesis_tag,
                    "active": item.active,
                },
                ["ts_code"],
            )
        session.commit()
    LOGGER.info("Initialized database and loaded %s watchlist stocks.", len(watchlist.stocks))


if __name__ == "__main__":
    run()
