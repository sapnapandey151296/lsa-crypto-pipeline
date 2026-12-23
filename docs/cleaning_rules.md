## Data Cleaning Rules

- Keep only the 13 columns in the data dictionary; rename to snake_case with units (`coin_id`, `symbol`, `name`, `price_usd`, `market_cap_usd`, `market_cap_rank`, `volume_24h_usd`, `high_24h_usd`, `low_24h_usd`, `pct_change_24h`, `circulating_supply`, `last_updated`, `extracted_at`). Drop `roi`, `max_supply`, and unused columns.
- `coin_id` → lower case, trimmed. `symbol` → upper case, trimmed. `name` → trimmed.
- Convert numeric columns with `pd.to_numeric(errors="coerce")`.
- Parse `last_updated` and `extracted_at` as UTC datetimes.
- Drop rows with no `coin_id`, `price_usd`, or `extracted_at`. Drop prices ≤ 0.
- De-duplicate on the natural key (`coin_id`, `extracted_at`).
- Add derived fields: `price_range_24h_pct` and `volume_to_mcap`.
- *(Added newly)* Drop rows with negative volume (`volume_24h_usd < 0`) or negative market cap (`market_cap_usd < 0`).
- *(Added newly)* If `high_24h_usd < low_24h_usd`, set both to `NaN` instead of dropping the row.
- *(Added newly)* Log a warning if `extracted_at` is more than 60 minutes behind `last_updated`.
