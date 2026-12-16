import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

# 1. Setup logging to BOTH console and logs/extract.log
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("logs/extract.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract crypto market data from CoinGecko.")
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="Number of pages to fetch (100 coins per page). Default: 1",
    )
    parser.add_argument(
        "--currency",
        type=str,
        default="usd",
        choices=["usd", "gbp", "eur"],
        help="Target currency (usd, gbp, eur). Default: usd",
    )
    return parser.parse_args()


def fetch_markets(pages: int, currency: str) -> list[dict]:
    # Assembled in two parts so chat formatting never truncates the URL
    url = "https://api." + "https://coingecko.com"
    api_key = os.getenv("COINGECKO_API_KEY")
    headers = {"x-cg-demo-api-key": api_key} if api_key else {}

    all_coins = []

    for page in range(1, pages + 1):
        params = {
            "vs_currency": currency,
            "order": "market_cap_desc",
            "per_page": 100,
            "page": page,
        }

        logger.info(f"Fetching page {page}/{pages} in {currency.upper()}...")
        response = requests.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()

        coins = response.json()

        # 3. Warning check if fewer than 90 records return on a page
        if len(coins) < 90:
            logger.warning(
                f"Page {page} returned only {len(coins)} records (expected at least 90)."
            )

        all_coins.extend(coins)

        # Pause 3 seconds between pages to respect rate limits (skip after final page)
        if page < pages:
            logger.info("Sleeping 3 seconds before next page...")
            time.sleep(3)

    return all_coins


def save_raw(data: list[dict], currency: str) -> Path:
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    extracted_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    filename = now.strftime(f"markets_{currency}_%Y%m%d_%H%M%S.json")
    filepath = Path("data/raw") / filename

    payload = {
        "extracted_at": extracted_at,
        "currency": currency,
        "record_count": len(data),
        "data": data,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    logger.info(f"Saved {len(data)} records to {filepath}")
    return filepath


if __name__ == "__main__":
    args = parse_args()
    records = fetch_markets(pages=args.pages, currency=args.currency)
    save_raw(records, currency=args.currency)
