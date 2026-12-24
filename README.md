# LSA Crypto Pipeline & Market Analytics Dashboard

[![ETL](https://github.com/sapnapandey151296/lsa-crypto-pipeline/actions/workflows/etl.yml/badge.svg)](https://github.com/sapnapandey151296/lsa-crypto-pipeline/actions)
[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://lsa-crypto-pipeline-sapna.streamlit.app/)

> **Live Dashboard:** [https://lsa-crypto-pipeline-sapna.streamlit.app/](https://lsa-crypto-pipeline-sapna.streamlit.app/)

> **Disclaimer:** *Analysis only. This project is for educational and informational purposes and does **not** constitute financial advice.*

---

## Project Summary & Problem Statement

Cryptocurrency markets operate 24/7 with rapid price swings, making it difficult to track dominance shifts, intraday volatility, and liquidity turnover using static snapshots alone.

This project solves that problem with an automated, end-to-end **Extract, Transform, Load (ETL) pipeline** that fetches top-100 CoinGecko market snapshots every 3 hours (UTC), cleans and validates records into a relational SQLite database (`data/crypto.db`), and powers an interactive 9-tab **Streamlit analytics dashboard** for real-time market exploration.

---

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
        ├──▶ GitHub Actions (.github/workflows/etl.yml)
        │    Scheduled Cloud Runs (every 3 hours UTC)
        │
        └──▶ Analytical SQL & Python (sql/analysis_queries.sql, src/analysis.py)
                │
                ▼  app/streamlit_app.py (@st.cache_data)
             Live Streamlit Dashboard (Streamlit Community Cloud)
```

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Data Source** | CoinGecko REST API (`/coins/markets`) | Fetches spot price, market cap, rank, supply, and 24h range/volume for top 100 coins |
| **Orchestration** | GitHub Actions (`.github/workflows/etl.yml`) | Runs scheduled cloud extractions every 3 hours (UTC) and commits updated snapshots |
| **ETL & Analytics** | Python, Pandas, SQLite | Cleans raw JSON payloads, derives volatility/turnover metrics, and executes window SQL |
| **Storage** | SQLite (`data/crypto.db`) | Lightweight relational warehouse storing historical market snapshots (`INSERT OR IGNORE`) |
| **Dashboard UI** | Streamlit, Plotly Express | 9-tab interactive web app with sidebar filters, KPIs, correlations, and CSV/JSON export |
| **Deployment** | Streamlit Community Cloud | Hosts the public dashboard with automatic redeployment on new database commits |

---

## Setup & How to Run

1. **Clone and set up virtual environment:**
   ```cmd
   git clone https://github.com/sapnapandey151296/lsa-crypto-pipeline.git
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

3. **Run the ETL pipeline:**
   ```cmd
   python src/pipeline.py                           # Extract new snapshot and load
   python src/pipeline.py --backfill                # Extract new + re-process all raw files
   python src/pipeline.py --skip-extract --backfill # Reload raw files without calling API
   ```

4. **Generate analytical reports (optional):**
   ```cmd
   python src/analysis.py
   ```

5. **Launch the Streamlit dashboard locally:**
   ```cmd
   streamlit run app/streamlit_app.py
   ```
   The dashboard opens in your browser at `http://localhost:8501`.

---

## Table Schema (`crypto_prices`)

Stored in `data/crypto.db` with composite primary key `(coin_id, extracted_at)`:

| Column | Data Type | Key / Constraints | Description |
| :--- | :--- | :--- | :--- |
| `coin_id` | `TEXT` | Primary Key | Unique coin identifier (e.g., `bitcoin`, `ethereum`) |
| `extracted_at` | `TEXT` | Primary Key | Snapshot capture timestamp (UTC) |
| `symbol` | `TEXT` | — | Uppercase ticker symbol |
| `name` | `TEXT` | — | Coin display name |
| `price_usd` | `REAL` | — | Current price in USD |
| `market_cap_usd` | `REAL` | — | Total market capitalization in USD |
| `market_cap_rank` | `INTEGER` | — | Market cap rank |
| `volume_24h_usd` | `REAL` | — | 24-hour trading volume in USD |
| `high_24h_usd` | `REAL` | — | 24-hour high price in USD |
| `low_24h_usd` | `REAL` | — | 24-hour low price in USD |
| `pct_change_24h` | `REAL` | — | 24-hour price change percentage |
| `circulating_supply` | `REAL` | — | Circulating supply |
| `price_range_24h_pct` | `REAL` | — | Derived 24-hour intraday volatility % |
| `volume_to_mcap` | `REAL` | — | Derived volume-to-market-cap ratio |
| `last_updated` | `TEXT` | — | Upstream refresh timestamp (UTC) |

---

## Live Dashboard & Screenshots

View the live deployed app at **[https://lsa-crypto-pipeline-sapna.streamlit.app/](https://lsa-crypto-pipeline-sapna.streamlit.app/)**.

### Market Overview Tab
Shows live data freshness status, top-100 market KPIs (Total Market Cap, 24h Volume, BTC Dominance, Snapshots Collected), Top-N market cap bar chart, market share treemap, and aggregate market cap over time.

![Market Overview Screenshot](assets/market_overview.png)

### Coin Detail Tab
Provides single-coin inspection with spot price, market cap, rank, and 24h change metrics alongside historical price, 24h volume, and market cap rank trajectory charts.

![Coin Detail Screenshot](assets/coin_detail.png)

---

## Key Insights

Based on the baseline report (`2026-12-07` to `2026-12-20`, 56 snapshots; live dashboard updates every 3 hours):

* **High Market Cap Concentration:** Bitcoin (**53.19%**, \$940.41B) and Ethereum (**10.67%**, \$188.66B) together hold **63.86%** of the top-100 market value, heavily anchoring overall market cap movements (~\$1.76T–\$1.84T).
* **Wide Mid-Cap Return Dispersion:** While large-cap leaders moved modestly over the baseline window (BTC **-1.89%**, ETH **+5.87%**), mid-cap tokens recorded sharp swings—led by **Ethena (`ENA`, +41.31%)** and **Morpho (`MORPHO`, +37.30%)** on the upside versus **o1 Exchange (`O`, -41.24%)** and **KuCoin Shares (`KCS`, -37.68%)** on the downside.
* **Volatility, Turnover & Data Quality Checks:** **Starknet (`STRK`)** recorded both the highest average intraday range (**32.92%**) and highest daily turnover (**0.9497** `volume_to_mcap`), while monitoring **USDT** and **USDC** spreads (around \$0.9995–\$0.9999 in USD runs) proved effective for catching an early non-USD currency test spike (around \$0.768).

---

## Limitations & Future Improvements

* **Storage Engine:** SQLite is ideal for lightweight GitHub Actions workflows, but migrating to **DuckDB** or a cloud warehouse (**BigQuery / Snowflake**) would accelerate analytical queries at larger scale.
* **Data Transformations:** Moving analytical SQL queries into **dbt (data build tool)** would enable automated schema tests, lineage documentation, and modular staging/mart layers.
* **Workflow Orchestration:** Replacing cron-based GitHub Actions with **Apache Airflow** or **Prefect** would provide richer retry policies, backfilling workflows, and task dependency monitoring.
* **Automated Alerting:** Adding Slack or email webhooks to trigger notifications when volatility, `volume_to_mcap`, or stablecoin peg deviations breach set thresholds.

---

## Credits

* Built by **Sapna Pandey** ([GitHub](https://github.com/sapnapandey151296))
* Market data provided by the [CoinGecko API](https://www.coingecko.com/en/api)
* Inspired by [clamytoe/de_capstone](https://github.com/clamytoe/de_capstone)
