import os
import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = os.path.join("data", "stock_market.db")

st.set_page_config(page_title="Indian Stock Trend & Risk Monitor", layout="wide")

@st.cache_data(ttl=600)
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        query = """
            SELECT
                f.ticker,
                d.company_name,
                d.sector,
                d.is_benchmark,
                f.trade_date,
                f.close_price,
                f.volume,
                f.daily_return_pct,
                f.ma_20,
                f.ma_50,
                f.volatility_30d,
                f.drawdown_pct
            FROM fact_daily_prices f
            JOIN dim_stocks d ON f.ticker = d.ticker
            ORDER BY f.ticker, f.trade_date
        """
        df = pd.read_sql_query(query, conn)
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df

def get_trend_badge(row):
    if pd.isna(row["ma_20"]) or pd.isna(row["ma_50"]):
        return "Neutral / Building History"
    if row["close_price"] > row["ma_20"] and row["close_price"] > row["ma_50"]:
        return "Uptrend (Above 20 & 50 MA)"
    if row["close_price"] < row["ma_20"] and row["close_price"] < row["ma_50"]:
        return "Pullback / Caution (Below 20 & 50 MA)"
    return "Consolidating / Watch"

df = load_data()
latest_date = df["trade_date"].max().strftime("%Y-%m-%d")
latest_df = df[df["trade_date"] == df["trade_date"].max()].copy()
latest_df["market_context"] = latest_df.apply(get_trend_badge, axis=1)

# --- Header ---
st.title("Indian Stock Market — Trend & Risk Monitor")
st.caption(
    f"Automated daily decision-support dashboard (not financial advice). "
    f"Last trading date in database: **{latest_date}** | Total rows tracked: **{len(df):,}**"
)

# --- Top KPI Row ---
nifty_row = latest_df[latest_df["is_benchmark"] == 1]
stocks_latest = latest_df[latest_df["is_benchmark"] == 0]

col1, col2, col3, col4 = st.columns(4)
if not nifty_row.empty:
    n = nifty_row.iloc[0]
    col1.metric("Nifty 50 Close", f"₹{n['close_price']:,.2f}", f"{n['daily_return_pct']:+.2f}%")

top_gainer = stocks_latest.sort_values("daily_return_pct", ascending=False).iloc[0]
col2.metric("Top Daily Gainer", top_gainer["ticker"].replace(".NS", ""), f"{top_gainer['daily_return_pct']:+.2f}%")

most_volatile = stocks_latest.sort_values("volatility_30d", ascending=False).iloc[0]
col3.metric("Highest 30d Volatility", most_volatile["ticker"].replace(".NS", ""), f"{most_volatile['volatility_30d']:.2f}%")

uptrend_count = (stocks_latest["market_context"] == "Uptrend (Above 20 & 50 MA)").sum()
col4.metric("Stocks in Uptrend", f"{uptrend_count} / {len(stocks_latest)}")

st.divider()

# --- Stock Deep Dive ---
st.subheader("Stock Trend Deep Dive (Price vs. Moving Averages)")
stock_options = stocks_latest["ticker"].tolist()
selected_ticker = st.selectbox(
    "Select a stock to inspect:",
    options=stock_options,
    format_func=lambda t: f"{t.replace('.NS', '')} — {stocks_latest.loc[stocks_latest['ticker'] == t, 'company_name'].values[0]}"
)

stock_df = df[df["ticker"] == selected_ticker].sort_values("trade_date").set_index("trade_date")
sel_latest = stocks_latest[stocks_latest["ticker"] == selected_ticker].iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Latest Close", f"₹{sel_latest['close_price']:,.2f}", f"{sel_latest['daily_return_pct']:+.2f}%")
c2.metric("30d Volatility", f"{sel_latest['volatility_30d']:.2f}%")
c3.metric("Drawdown from Peak", f"{sel_latest['drawdown_pct']:.2f}%")
c4.metric("Trend Context", sel_latest["market_context"].split(" (")[0])

chart_df = stock_df[["close_price", "ma_20", "ma_50"]].rename(
    columns={"close_price": "Close Price (₹)", "ma_20": "20-Day MA", "ma_50": "50-Day MA"}
)
st.line_chart(chart_df, use_container_width=True)

st.divider()

# --- Full Market Summary Table ---
st.subheader("Latest Market Snapshot (All Tracked Stocks)")
summary_cols = [
    "ticker", "company_name", "sector", "close_price",
    "daily_return_pct", "ma_20", "ma_50", "volatility_30d",
    "drawdown_pct", "market_context"
]
display_df = stocks_latest[summary_cols].sort_values("sector").reset_index(drop=True)
st.dataframe(display_df, use_container_width=True)

st.subheader("Sector Average Daily Return (%)")
sector_perf = stocks_latest.groupby("sector")["daily_return_pct"].mean().sort_values(ascending=False)
st.bar_chart(sector_perf, use_container_width=True)