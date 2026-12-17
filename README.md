# LSA Crypto Pipeline

![ETL](https://github.com)

Automated ETL data pipeline fetching CoinGecko market snapshots, cleaning and validating records, and loading historical prices into SQLite.

## Architecture

```text
CoinGecko API (/coins/markets)
        │
        ▼  src/extract.py
Raw JSON Snapshots (data/raw/markets_YYYYMMDD_HHMMSS.json)
        │
        ▼  src/transform.py (clean + derive + validate)
Validated DataFrame
        │
        ▼  src/load.py (INSERT OR IGNORE)
SQLite Database (data/crypto.db -> crypto_prices)
        │
        ▼  GitHub Actions (.github/workflows/etl.yml)
Scheduled Cloud Runs (every 3 hours UTC)
```

## Setup & How to Run

1. **Clone and set up virtual environment:**
   ```cmd
   git clone https://github.com
   cd lsa-crypto-pipeline
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Add API key (optional):**
   Create `.env` in the root directory:
   ```env
   COINGECKO_API_KEY=your_api_key_here
   ```

3. **Run the pipeline:**
   ```cmd
   python src/pipeline.py                           # Extract new snapshot and load
   python src/pipeline.py --backfill                # Extract new + re-process all raw files
   python src/pipeline.py --skip-extract --backfill # Reload raw files without calling API
   ```

## Table Schema (`crypto_prices`)

Stored in `data/crypto.db` with composite primary key `(coin_id, extracted_at)`:

- `coin_id` (`TEXT`, Primary Key): Unique coin identifier
- `extracted_at` (`TEXT`, Primary Key): Snapshot capture timestamp (UTC)
- `symbol` (`TEXT`): Uppercase ticker symbol
- `name` (`TEXT`): Coin display name
- `price_usd` (`REAL`): Current price in USD
- `market_cap_usd` (`REAL`): Total market capitalization in USD
- `market_cap_rank` (`INTEGER`): Market cap rank
- `volume_24h_usd` (`REAL`): 24-hour trading volume in USD
- `high_24h_usd` (`REAL`): 24-hour high price in USD
- `low_24h_usd` (`REAL`): 24-hour low price in USD
- `pct_change_24h` (`REAL`): 24-hour price change percentage
- `circulating_supply` (`REAL`): Circulating supply
- `price_range_24h_pct` (`REAL`): Derived 24-hour intraday volatility %
- `volume_to_mcap` (`REAL`): Derived volume-to-market-cap ratio
- `last_updated` (`TEXT`): Upstream refresh timestamp (UTC)
