# Crypto Market Insights Report

> **Disclaimer:** Analysis only. This report is not financial advice.

> **Note on Live Updates & Expected Volatility Ranges:** The figures below reflect a baseline snapshot window (`2026-12-07` to `2026-12-20`, `56` snapshots). Because GitHub Actions appends new snapshots every 3 hours, live dashboard metrics will shift continuously—expect BTC dominance to fluctuate within a **~50%–56%** range, aggregate top-100 market cap to move across **~$1.65T–$1.85T**, and individual altcoin returns or intraday ranges to swing **±10%–40%+** as market volatility evolves.

## 1. Bitcoin & Ethereum Market Dominance
- **Question:** What share of the top-100 market cap do Bitcoin and Ethereum hold?
- **Method:** Calculated each coin's percentage share of total snapshot market capitalization from the baseline snapshot (`2026-12-20 18:39:05 UTC`) in `data/crypto.db`.
- **Finding:** Bitcoin holds **53.19%** (\$940.41B) and Ethereum holds **10.67%** (\$188.66B) of total tracked market cap. Combined, BTC and ETH account for **63.86%** of the top-100 market value.
- **So what?** Overall market cap trends are heavily anchored by Bitcoin and Ethereum, so dashboards should display BTC/ETH dominance alongside total market cap to avoid hiding altcoin movements.

## 2. Biggest Gainers & Losers Over the Collection Window
- **Question:** Which 5 coins gained the most, and which 5 lost the most, between their first and last recorded snapshots?
- **Method:** Compared `first_price` and `last_price` per coin across all 56 baseline snapshots (`2026-12-07` to `2026-12-20`) using SQL window functions.
- **Finding:**
  - **Top 5 Gainers:** Ethena (`ENA`, **+41.31%**), Morpho (`MORPHO`, **+37.30%**), Lighter (`LIT`, **+28.12%**), Litecoin (`LTC`, **+26.40%**), and Venice Token (`VVV`, **+24.62%**).
  - **Top 5 Losers:** o1 Exchange (`O`, **-41.24%**), KuCoin Shares (`KCS`, **-37.68%**), Starknet (`STRK`, **-35.36%**), Quack AI (`Q`, **-33.18%**), and Zama (`ZAMA`, **-30.46%**).
- **So what?** Mid-cap tokens show much wider multi-day swings than large-cap assets like BTC (-1.89%) and ETH (+5.87%), making window return comparisons useful for spotting high-momentum movers.

## 3. Volatility & Liquidity Turnover (`volume_to_mcap`)
- **Question:** Which coins are the most volatile and trade the most relative to their market capitalization?
- **Method:** Averaged intraday price range (`price_range_24h_pct`) and volume-to-market-cap ratio (`volume_to_mcap`) per coin across snapshots.
- **Finding:** Among coins with multiple observations, **Starknet (`STRK`)** recorded both the highest average intraday range (**32.92%**) and one of the highest turnover ratios (**0.9497**, meaning ~95% of its market cap traded daily), alongside **THORChain (`RUNE`, 0.7107)** and **Bitway (`BTW`, 27.77% daily range)**.
- **So what?** A high `volume_to_mcap` ratio indicates high trading velocity and relative liquidity, which frequently pairs with sharper daily price swings.

## 4. Market Cap Trend & Stablecoin Data Quality Check
- **Question:** Did total market cap trend up or down across the window, and did `USDT` and `USDC` remain stable?
- **Method:** Tracked snapshot-level sums of `market_cap_usd` and `volume_24h_usd`, and checked min/max bounds for `USDT` and `USDC`.
- **Finding:** Across standard 100-coin snapshots, total market cap stayed flat around **\$1.76T–\$1.77T** (\$1.7671T at start vs. \$1.7679T at end), while 24h volume declined from **\$169.82B** to **\$63.22B**. `USDT` (\$0.9997 → \$0.9995) and `USDC` (\$0.9999 → \$0.9997) held their \$1.00 peg in USD runs, though an early snapshot dipped to ~\$0.768 across all stablecoins due to a non-USD currency API test run.
- **So what?** Tracking stablecoin min/max spreads acts as an effective automated sanity check for catching currency or unit mismatches in raw API extractions.
