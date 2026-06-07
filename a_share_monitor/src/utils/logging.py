import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Configure compact console logging for jobs and dashboard helpers."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
