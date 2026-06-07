from __future__ import annotations

from src.jobs.recompute_scores import run as recompute_scores
from src.jobs.update_daily import run as update_daily
from src.jobs.update_financials import run as update_financials


def run() -> None:
    update_daily()
    update_financials()
    recompute_scores()


if __name__ == "__main__":
    run()
