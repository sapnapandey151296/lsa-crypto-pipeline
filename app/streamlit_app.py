"""Week 3: LSA Crypto Market Dashboard (Streamlit).

Run locally from the project root:
    streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "crypto.db"

st.set_page_config(page_title="Cryptocurrency Market Analytics Dashboard", page_icon="📈", layout="wide")


# ---------------------------------------------------------------- data loading
@st.cache_data(ttl=600)
def load_data() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT * FROM crypto_prices", conn)
    df["extracted_at"] = pd.to_datetime(df["extracted_at"], utc=True)
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True, errors="coerce")
    return df.sort_values(["coin_id", "extracted_at"])


def human(n: float) -> str:
    """Format large numbers: 1.23T, 45.6B, 7.8M."""
    for unit, size in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= size:
            return f"{n / size:,.2f}{unit}"
    return f"{n:,.2f}"


if not DB_PATH.exists():
    st.error("Database not found. Run `python src/pipeline.py` first, then refresh.")
    st.stop()

df = load_data()
if df.empty:
    st.warning("The database is empty. Run the pipeline to collect some snapshots.")
    st.stop()

latest_ts = df["extracted_at"].max()
latest = df[df["extracted_at"] == latest_ts].sort_values("market_cap_rank")

# ---------------------------------------------------------------- sidebar
st.sidebar.title("Filters")
top_n = st.sidebar.slider("Top N coins (overview)", 5, 50, 15, step=5)

coin_options = latest["coin_id"].tolist()
default_coins = latest.head(5)["coin_id"].tolist()
selected = st.sidebar.multiselect("Coins (trends)", coin_options, default=default_coins)

min_d, max_d = df["extracted_at"].min().date(), df["extracted_at"].max().date()
date_range = st.sidebar.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:  # the user has picked only one date so far
    start = end = date_range[0] if isinstance(date_range, tuple) else date_range

mask = (df["extracted_at"].dt.date >= start) & (df["extracted_at"].dt.date <= end)
filtered = df[mask]

st.sidebar.markdown("---")
st.sidebar.caption("Built by Sapna Pandey · [GitHub repo](https://github.com/sapnapandey151296/lsa-crypto-pipeline/)")

# ---------------------------------------------------------------- header + KPIs
st.title("📈 Cryptocurrency Market Analytics Dashboard")
hours_old = (pd.Timestamp.now(tz="UTC") - latest_ts).total_seconds() / 3600
st.caption(
    "Data source: CoinGecko /coins/markets API | Automated ETL via GitHub Actions (runs every 3 hours UTC) | "
    "Analysis only — not financial advice."
)

total_mcap = latest["market_cap_usd"].sum()
btc = latest.loc[latest["coin_id"] == "bitcoin", "market_cap_usd"]
btc_dom = (btc.iloc[0] / total_mcap * 100) if not btc.empty and total_mcap else float("nan")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total market cap (top 100)", f"${human(total_mcap)}")
k2.metric("24h volume", f"${human(latest['volume_24h_usd'].sum())}")
k3.metric("BTC dominance", f"{btc_dom:.1f}%")
k4.metric("Snapshots collected", f"{df['extracted_at'].nunique():,}")

# ---------------------------------------------------------------- tabs
tab_overview, tab_trends, tab_movers, tab_vol, tab_data = st.tabs(
    ["Market overview", "Price trends", "Movers", "Volatility", "Data"]
)

with tab_overview:
    top = latest.head(top_n)
    c1, c2 = st.columns(2)
    fig = px.bar(top, x="symbol", y="market_cap_usd", title=f"Top {top_n} by market cap",
                 labels={"market_cap_usd": "Market cap (USD)", "symbol": ""})
    c1.plotly_chart(fig, width="stretch")
    fig = px.treemap(top, path=["symbol"], values="market_cap_usd", title="Market cap share")
    c2.plotly_chart(fig, width="stretch")

    trend = filtered.groupby("extracted_at", as_index=False)["market_cap_usd"].sum()
    fig = px.line(trend, x="extracted_at", y="market_cap_usd", markers=True,
                  title="Total market cap over time",
                  labels={"extracted_at": "Snapshot (UTC)", "market_cap_usd": "USD"})
    st.plotly_chart(fig, width="stretch")

with tab_trends:
    if not selected:
        st.info("Select at least one coin in the sidebar.")
    else:
        sub = filtered[filtered["coin_id"].isin(selected)].copy()
        normalise = st.toggle("Normalise to 100 at start (compare % performance)", value=True)
        y = "price_usd"
        if normalise:
            sub["indexed"] = sub["price_usd"] / sub.groupby("coin_id")["price_usd"].transform("first") * 100
            y = "indexed"
        fig = px.line(sub, x="extracted_at", y=y, color="symbol", markers=True,
                      title="Indexed price (start = 100)" if normalise else "Price (USD)",
                      labels={"extracted_at": "Snapshot (UTC)", y: "Index" if normalise else "USD"})
        st.plotly_chart(fig, width="stretch")

with tab_movers:
    c1, c2 = st.columns(2)
    gainers = latest.nlargest(10, "pct_change_24h")
    losers = latest.nsmallest(10, "pct_change_24h")
    c1.plotly_chart(px.bar(gainers, x="pct_change_24h", y="symbol", orientation="h",
                           title="Top 10 gainers (24h %)", color_discrete_sequence=["#2e7d32"],
                           labels={"pct_change_24h": "% change", "symbol": ""}),
                    width="stretch")
    c2.plotly_chart(px.bar(losers, x="pct_change_24h", y="symbol", orientation="h",
                           title="Top 10 losers (24h %)", color_discrete_sequence=["#c62828"],
                           labels={"pct_change_24h": "% change", "symbol": ""}),
                    width="stretch")

with tab_vol:
    vol = (filtered.groupby("symbol", as_index=False)
           .agg(avg_range=("price_range_24h_pct", "mean"),
                avg_turnover=("volume_to_mcap", "mean"),
                mcap=("market_cap_usd", "last"))
           .dropna())
    fig = px.scatter(vol, x="avg_range", y="avg_turnover", size="mcap", hover_name="symbol",
                     log_y=True, title="Volatility vs turnover (bubble = market cap)",
                     labels={"avg_range": "Avg 24h high-low range (%)",
                             "avg_turnover": "Volume / market cap (log)"})
    st.plotly_chart(fig, width="stretch")

with tab_data:
    st.dataframe(filtered, width="stretch", hide_index=True)
    st.download_button("⬇️ Download filtered data (CSV)", filtered.to_csv(index=False),
                       file_name="crypto_prices_filtered.csv", mime="text/csv")

# TODO (Week 3, Day 4): add at least three enhancements from the README.
