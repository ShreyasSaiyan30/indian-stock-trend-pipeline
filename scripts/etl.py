import os
import sqlite3
import pandas as pd
import yfinance as yf

DB_PATH = os.path.join("data", "stock_market.db")
os.makedirs("data", exist_ok=True)

STOCKS = [
    ("^NSEI", "Nifty 50 Index", "Benchmark", 1),
    ("TCS.NS", "Tata Consultancy Services", "IT", 0),
    ("INFY.NS", "Infosys", "IT", 0),
    ("WIPRO.NS", "Wipro", "IT", 0),
    ("HDFCBANK.NS", "HDFC Bank", "Banking", 0),
    ("ICICIBANK.NS", "ICICI Bank", "Banking", 0),
    ("SBIN.NS", "State Bank of India", "Banking", 0),
    ("RELIANCE.NS", "Reliance Industries", "Energy & Conglomerate", 0),
    ("BHARTIARTL.NS", "Bharti Airtel", "Telecom", 0),
    ("ITC.NS", "ITC Limited", "FMCG", 0),
    ("MARUTI.NS", "Maruti Suzuki India", "Auto", 0),
]

def init_db(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dim_stocks (
            ticker TEXT PRIMARY KEY,
            company_name TEXT,
            sector TEXT,
            is_benchmark INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fact_daily_prices (
            ticker TEXT,
            trade_date TEXT,
            open_price REAL,
            high_price REAL,
            low_price REAL,
            close_price REAL,
            volume INTEGER,
            daily_return_pct REAL,
            ma_20 REAL,
            ma_50 REAL,
            volatility_30d REAL,
            drawdown_pct REAL,
            PRIMARY KEY (ticker, trade_date),
            FOREIGN KEY (ticker) REFERENCES dim_stocks(ticker)
        )
    """)
    cur.executemany("""
        INSERT OR REPLACE INTO dim_stocks (ticker, company_name, sector, is_benchmark)
        VALUES (?, ?, ?, ?)
    """, STOCKS)
    conn.commit()

def fetch_and_transform(ticker):
    df = yf.download(ticker, period="1y", interval="1d", progress=False, auto_adjust=False)
    if df.empty:
        print(f"[WARNING] No data returned for {ticker}")
        return None

    # Handle multi-index columns returned by newer yfinance versions
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index()
    df["trade_date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    df["ticker"] = ticker

    df["open_price"] = df["Open"].round(2)
    df["high_price"] = df["High"].round(2)
    df["low_price"] = df["Low"].round(2)
    df["close_price"] = df["Close"].round(2)
    df["volume"] = df["Volume"].fillna(0).astype(int)

    # Analytical metrics
    df["daily_return_pct"] = (df["close_price"].pct_change() * 100).round(2)
    df["ma_20"] = df["close_price"].rolling(window=20).mean().round(2)
    df["ma_50"] = df["close_price"].rolling(window=50).mean().round(2)
    df["volatility_30d"] = df["daily_return_pct"].rolling(window=30).std().round(2)

    running_peak = df["close_price"].cummax()
    df["drawdown_pct"] = (((df["close_price"] - running_peak) / running_peak) * 100).round(2)

    # Quality check: drop invalid prices
    df = df[df["close_price"] > 0]

    cols = [
        "ticker", "trade_date", "open_price", "high_price", "low_price",
        "close_price", "volume", "daily_return_pct", "ma_20", "ma_50",
        "volatility_30d", "drawdown_pct"
    ]
    return df[cols]

def main():
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    total_inserted = 0

    for ticker, name, _, _ in STOCKS:
        print(f"Processing {ticker} ({name})...")
        df = fetch_and_transform(ticker)
        if df is None or df.empty:
            continue

        rows = df.where(pd.notnull(df), None).values.tolist()
        before = conn.total_changes
        conn.executemany("""
            INSERT OR IGNORE INTO fact_daily_prices (
                ticker, trade_date, open_price, high_price, low_price,
                close_price, volume, daily_return_pct, ma_20, ma_50,
                volatility_30d, drawdown_pct
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)
        conn.commit()
        inserted = conn.total_changes - before
        total_inserted += inserted
        print(f"  -> Checked {len(rows)} rows, inserted {inserted} new rows.")

    conn.close()
    print(f"\nDone! Total new rows inserted into {DB_PATH}: {total_inserted}")

if __name__ == "__main__":
    main()