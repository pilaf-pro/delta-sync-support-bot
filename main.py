import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from scraper import scrape_to_files
from upload_store import get_client, load_state, sync_articles_to_gemini

LOG_DIR = Path("logs")


def setup_logger() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("optibot_sync")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    file_handler = logging.FileHandler(LOG_DIR / "sync.log", encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
    return logger


def run() -> int:
    logger = setup_logger()
    started_at = datetime.now(timezone.utc).isoformat()
    logger.info("Starting daily sync at %s", started_at)

    articles = scrape_to_files(limit=40)
    logger.info("Scraped %d articles", len(articles))

    client = get_client()
    state = load_state()
    summary = sync_articles_to_gemini(client, state)
    logger.info("Delta summary: %s", json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Exception as exc:
        logging.basicConfig(level=logging.ERROR)
        logging.error("DAILY_JOB_FAILED: %s", exc)
        sys.exit(1)
