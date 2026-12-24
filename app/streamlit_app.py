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

# UX POLISH: Match browser tab title to the main dashboard heading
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
# ENHANCEMENT 1: Data freshness indicator (turns red if older than 6 hours)
st.title("📈 Cryptocurrency Market Analytics Dashboard")
hours_old = (pd.Timestamp.now(tz="UTC") - latest_ts).total_seconds() / 3600
if hours_old > 6:
    st.markdown(f":red[**Data Freshness Warning:** Last updated {hours_old:.1f} hours ago]")
else:
    st.markdown(f":green[**Data Fresh:** Last updated {hours_old:.1f} hours ago]")

# UX POLISH: Visible data source and not-financial-advice disclaimer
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

# ---------------------------------------------------------------- header + KPIs
# ENHANCEMENTS 2–5: Add Insights, Coin detail, Rank movers, and Correlation tabs
tab_overview, tab_trends, tab_movers, tab_vol, tab_data, tab_detail, tab_ranks, tab_corr, tab_insights = st.tabs(
    ["Market overview", "Price trends", "Movers", "Volatility", "Data", "Coin detail", "Rank movers", "Correlations", "Insights"]
)

with tab_overview:
    top = latest.head(top_n)
    c1, c2 = st.columns(2)

    # UX POLISH: Explicit units (USD) in chart titles and axis labels
    fig = px.bar(top, x="symbol", y="market_cap_usd", title=f"Top {top_n} by market cap (USD)",
                 labels={"market_cap_usd": "Market cap (USD)", "symbol": "Coin"})
    c1.plotly_chart(fig, use_container_width=True)
    fig = px.treemap(top, path=["symbol"], values="market_cap_usd", title="Market cap share")
    c2.plotly_chart(fig, use_container_width=True)

    if filtered.empty:
        st.info("No snapshots available for the selected date range.")
    else:
        trend = filtered.groupby("extracted_at", as_index=False)["market_cap_usd"].sum()
        fig = px.line(trend, x="extracted_at", y="market_cap_usd", markers=True,
                      title="Total market cap over time (USD)",
                      labels={"extracted_at": "Snapshot (UTC)", "market_cap_usd": "Market cap (USD)"})
        st.plotly_chart(fig, use_container_width=True)

with tab_trends:
    # UX POLISH: Works with 1 coin selected and with 0 coins selected (shows st.info, not an error)
    if not selected:
        st.info("Select at least one coin in the sidebar.")
    elif filtered.empty:
        st.info("No snapshots available for the selected date range.")
    else:
        sub = filtered[filtered["coin_id"].isin(selected)].copy()
        if sub.empty:
            st.info("No data available for the selected coins in this date range.")
        else:
            normalise = st.toggle("Normalise to 100 at start (compare % performance)", value=True)
            y = "price_usd"
            if normalise:
                sub["indexed"] = sub["price_usd"] / sub.groupby("coin_id")["price_usd"].transform("first") * 100
                y = "indexed"
            fig = px.line(sub, x="extracted_at", y=y, color="symbol", markers=True,
                      title="Indexed price (start = 100)" if normalise else "Price (USD)",
                      labels={"extracted_at": "Snapshot (UTC)", y: "Index (%)" if normalise else "Price (USD)"})
            st.plotly_chart(fig, use_container_width=True)

with tab_movers:
    c1, c2 = st.columns(2)
    gainers = latest.nlargest(10, "pct_change_24h")
    losers = latest.nsmallest(10, "pct_change_24h")
    c1.plotly_chart(px.bar(gainers, x="pct_change_24h", y="symbol", orientation="h",
                           title="Top 10 gainers (24h %)", color_discrete_sequence=["#2e7d32"],
                           labels={"pct_change_24h": "% change", "symbol": ""}),
                    use_container_width=True)
    c2.plotly_chart(px.bar(losers, x="pct_change_24h", y="symbol", orientation="h",
                           title="Top 10 losers (24h %)", color_discrete_sequence=["#c62828"],
                           labels={"pct_change_24h": "% change", "symbol": ""}),
                    use_container_width=True)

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
    st.plotly_chart(fig, use_container_width=True)

with tab_data:
    if filtered.empty:
        st.info("No records match the selected date range.")
    else:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        
        # ENHANCEMENT 6: Format dropdown (CSV or JSON) with a single download button
        export_fmt = st.selectbox("Select export format", ["CSV", "JSON"])
        if export_fmt == "CSV":
            st.download_button(
                "⬇️ Download filtered data (CSV)",
                filtered.to_csv(index=False),
                file_name="crypto_prices_filtered.csv",
                mime="text/csv",
            )
        else:
            st.download_button(
                "⬇️ Download filtered data (JSON)",
                filtered.to_json(orient="records", date_format="iso", indent=2),
                file_name="crypto_prices_filtered.json",
                mime="application/json",
            )

# ENHANCEMENT 3: Coin detail view (selectbox + latest stats + price, volume, and rank over time)
with tab_detail:
    chosen_coin = st.selectbox("Select a coin", latest["coin_id"].tolist())
    coin_latest = latest[latest["coin_id"] == chosen_coin].iloc[0]
    coin_hist = filtered[filtered["coin_id"] == chosen_coin].sort_values("extracted_at")

    # UX POLISH: Large numbers formatted with human() ($1.23T, $45.6B)
    m1, m2, m3, m4 = st.columns(4)
    price_val = coin_latest["price_usd"]
    formatted_price = f"${human(price_val)}" if price_val >= 1 else f"${price_val:,.4f}"
    m1.metric("Price (USD)", formatted_price)
    m2.metric("Market cap (USD)", f"${human(coin_latest['market_cap_usd'])}")
    m3.metric("Market cap rank", f"#{int(coin_latest['market_cap_rank'])}")
    pct_24 = coin_latest["pct_change_24h"]
    m4.metric("24h change (%)", f"{pct_24:+.2f}%" if pd.notna(pct_24) else "N/A")

    if coin_hist.empty:
        st.info("No historical records for this coin in the selected date range.")
    else:
        c1, c2 = st.columns(2)
        c1.plotly_chart(
            px.line(coin_hist, x="extracted_at", y="price_usd", markers=True,
                    title=f"{coin_latest['name']} price over time (USD)",
                    labels={"extracted_at": "Snapshot (UTC)", "price_usd": "Price (USD)"}),
            use_container_width=True,
        )
        c2.plotly_chart(
            px.bar(coin_hist, x="extracted_at", y="volume_24h_usd",
                   title=f"{coin_latest['name']} 24h volume over time (USD)",
                   labels={"extracted_at": "Snapshot (UTC)", "volume_24h_usd": "Volume (USD)"}),
            use_container_width=True,
        )
        fig_rank = px.line(coin_hist, x="extracted_at", y="market_cap_rank", markers=True,
                           title=f"{coin_latest['name']} market cap rank over time",
                           labels={"extracted_at": "Snapshot (UTC)", "market_cap_rank": "Rank (#1 = Top)"})
        fig_rank.update_yaxes(autorange="reversed")
        st.plotly_chart(fig_rank, use_container_width=True)

# ENHANCEMENT 4: Rank-change table using Day 1 SQL logic (first rank vs latest rank)
with tab_ranks:
    rank_query = """
    WITH ranks AS (
        SELECT coin_id, symbol, name,
               FIRST_VALUE(market_cap_rank) OVER w AS first_rank,
               LAST_VALUE(market_cap_rank)  OVER w AS last_rank,
               ROW_NUMBER() OVER (PARTITION BY coin_id ORDER BY extracted_at) AS rn
        FROM crypto_prices
        WHERE market_cap_rank IS NOT NULL
        WINDOW w AS (PARTITION BY coin_id ORDER BY extracted_at
                     ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
    )
    SELECT coin_id, symbol, name, first_rank, last_rank,
           (first_rank - last_rank) AS ranks_moved
    FROM ranks
    WHERE rn = 1 AND first_rank != last_rank
    ORDER BY ABS(ranks_moved) DESC
    LIMIT 20;
    """
    with sqlite3.connect(DB_PATH) as conn:
        rank_movers_df = pd.read_sql_query(rank_query, conn)
    st.subheader("Top Rank Movers (+ = Climbed, - = Dropped)")
    st.dataframe(rank_movers_df, use_container_width=True, hide_index=True)

# ENHANCEMENT 5: Correlation heatmap of price changes between the top 10 coins
with tab_corr:
    top10_ids = latest.head(10)["coin_id"].tolist()
    pivot_returns = (
        filtered[filtered["coin_id"].isin(top10_ids)]
        .pivot_table(index="extracted_at", columns="symbol", values="price_usd")
        .pct_change()
        .dropna(how="all")
    )
    if len(pivot_returns) < 2:
        st.info("Select a date range with at least 3 snapshots to compute price correlations.")
    else:
        corr_matrix = pivot_returns.corr().round(2)
        fig_corr = px.imshow(
            corr_matrix, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
            title="Price return correlation matrix — top 10 coins (%)",
            labels={"color": "Correlation"},
        )
        st.plotly_chart(fig_corr, use_container_width=True)

# ENHANCEMENT 2: Insights tab rendering reports/insights.md
with tab_insights:
    insights_path = Path(__file__).resolve().parents[1] / "reports" / "insights.md"
    if insights_path.exists():
        st.markdown(insights_path.read_text(encoding="utf-8"))
    else:
        st.info("reports/insights.md not found. Add your insights report to display it here.")

