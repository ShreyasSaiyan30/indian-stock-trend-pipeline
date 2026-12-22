# Indian Stock Market — Trend & Risk Monitor

An automated end-to-end data pipeline and live Streamlit dashboard tracking **10 Nifty 50 stocks** across 5 sectors alongside the **Nifty 50 Index (`^NSEI`)** benchmark. Built to replace emotional reactions to single-day price swings with objective trend, volatility, and drawdown metrics.

**Live Dashboard:** [indian-stock-trend-pipeline.streamlit.app](https://indian-stock-trend-pipeline-nqgv7xnvvhmyqeykppb4lx.streamlit.app/)

---

## Problem Statement
Retail investors often react emotionally to daily stock price jumps without context on whether a stock is genuinely trending, unusually volatile, or simply moving with the broader market. This project automates daily collection and analysis of NSE closing data into a lightweight, zero-maintenance decision-support dashboard.

> *Disclaimer: This project is for educational and data engineering portfolio purposes only — not financial advice.*

---

## Architecture
```text
yfinance (NSE Daily Data)
        │
        ▼
GitHub Actions (Mon–Fri, 5:00 PM IST)
        │
        ▼
scripts/etl.py (Extract → Transform → Quality Checks)
        │
        ▼
SQLite Database (data/stock_market.db)
        │  (dim_stocks + fact_daily_prices, incremental INSERT OR IGNORE)
        ▼
Streamlit Community Cloud (app.py — Live Public Dashboard)
```

---

## Database Schema (Star-Like Design)

### `dim_stocks` (Static Metadata)
| Column | Type | Description |
| :--- | :--- | :--- |
| `ticker` | TEXT (PK) | NSE ticker symbol (e.g., `RELIANCE.NS`, `^NSEI`) |
| `company_name` | TEXT | Full company or index name |
| `sector` | TEXT | Sector classification (IT, Banking, Auto, FMCG, Telecom, Energy, Benchmark) |
| `is_benchmark` | INTEGER | `1` for Nifty 50 (`^NSEI`), `0` for individual stocks |

### `fact_daily_prices` (Daily Time-Series Facts)
| Column | Type | Description |
| :--- | :--- | :--- |
| `ticker` | TEXT (PK, FK) | References `dim_stocks.ticker` |
| `trade_date` | TEXT (PK) | Trading date (`YYYY-MM-DD`) |
| `open_price`, `high_price`, `low_price`, `close_price` | REAL | Daily OHLC prices (INR) |
| `volume` | INTEGER | Daily share volume traded |
| `daily_return_pct` | REAL | Day-over-day percentage price change |
| `ma_20` / `ma_50` | REAL | 20-day and 50-day rolling moving averages |
| `volatility_30d` | REAL | 30-day rolling standard deviation of daily returns |
| `drawdown_pct` | REAL | Percentage drop from the stock's running peak |

---

## Key Metrics Explained Simply
* **20-Day & 50-Day Moving Averages (`ma_20`, `ma_50`):** Smooth out daily noise to show short-term and medium-term price direction.
* **30-Day Volatility (`volatility_30d`):** Measures how wildly a stock swings day to day. Higher volatility indicates higher short-term risk.
* **Drawdown (`drawdown_pct`):** Shows how far a stock is currently down from its recent highest price (e.g., `-8%` means 8% below peak).
* **Trend Context Badge:** Neutral classification (`Uptrend`, `Consolidating / Watch`, `Pullback / Caution`) based on where the latest close sits relative to its 20-day and 50-day moving averages.

---

## Data Engineering Highlights
* **Idempotent Incremental Loading:** Uses a composite primary key `(ticker, trade_date)` with `INSERT OR IGNORE` so re-running the pipeline never inserts duplicate rows.
* **Data Quality Guards:** Validates and drops invalid records (`close_price <= 0`) before database insertion.
* **Automated Scheduling:** GitHub Actions runs `scripts/etl.py` every weekday at 11:30 AM UTC (5:00 PM IST, after NSE closes) and commits the updated `data/stock_market.db` back to the repository.

---

## Tracked Basket
* **Benchmark:** `^NSEI` (Nifty 50 Index)
* **IT:** `TCS.NS`, `INFY.NS`, `WIPRO.NS`
* **Banking:** `HDFCBANK.NS`, `ICICIBANK.NS`, `SBIN.NS`
* **Energy & Conglomerate:** `RELIANCE.NS`
* **Telecom:** `BHARTIARTL.NS`
* **FMCG:** `ITC.NS`
* **Auto:** `MARUTI.NS`

---

## Tech Stack
* **Language:** Python 3.11+
* **Data & ETL:** `yfinance`, `pandas`, `sqlite3`
* **Automation:** GitHub Actions (`.github/workflows/daily_pipeline.yml`)
* **Dashboard & Hosting:** Streamlit & Streamlit Community Cloud

---

## Run Locally
```bash
git clone https://github.com/ShreyasSaiyan30/indian-stock-trend-pipeline.git
cd indian-stock-trend-pipeline
pip install -r requirements.txt
python scripts/etl.py
streamlit run app.py
```
