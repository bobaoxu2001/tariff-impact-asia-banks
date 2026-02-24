"""
Fetch real stock data for Asia-exposed vs US-domestic banks around Trump tariff events.
Uses yfinance API for historical price and volume data.
"""

import yfinance as yf
import pandas as pd
import sqlite3
import os
from datetime import datetime

TICKERS = {
    "asia_exposed": {
        "HSBC":  "HSBA.L",
        "StanChart": "STAN.L",
        "DBS":   "D05.SI",
    },
    "us_domestic": {
        "JPMorgan": "JPM",
        "BofA":     "BAC",
        "WellsFargo": "WFC",
        "Citigroup":  "C",
    },
    "benchmarks": {
        "SP500": "^GSPC",
        "FinancialsETF": "XLF",
        "HangSeng": "^HSI",
    },
}

TARIFF_EVENTS = [
    {"date": "2025-04-02", "label": "Liberation Day tariffs announced",
     "description": "10% baseline tariff on all imports + country-specific reciprocal tariffs"},
    {"date": "2025-04-09", "label": "China tariffs hit 145%",
     "description": "US raises China-specific tariffs to 145% after retaliatory escalation"},
    {"date": "2025-04-10", "label": "90-day pause (excl. China)",
     "description": "Trump pauses reciprocal tariffs for 90 days for most countries, China excluded"},
    {"date": "2025-05-12", "label": "US-China Geneva agreement",
     "description": "US-China agree to temporarily reduce tariffs for 90 days following Geneva talks"},
    {"date": "2025-08-12", "label": "90-day truce expires",
     "description": "Geneva agreement 90-day window expires, uncertainty returns"},
    {"date": "2026-02-07", "label": "Supreme Court strikes IEEPA tariffs",
     "description": "Supreme Court rules IEEPA does not authorize presidential tariff authority"},
]

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DATA_DIR, "stocks.db")


def fetch_all_data(start: str = "2025-01-01", end: str = "2026-02-24") -> pd.DataFrame:
    """Download daily OHLCV data for all tickers from yfinance."""
    all_tickers = {}
    for group in TICKERS.values():
        all_tickers.update(group)

    frames = []
    for name, ticker in all_tickers.items():
        print(f"  Fetching {name} ({ticker})...")
        df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
        if df.empty:
            print(f"  WARNING: No data for {name} ({ticker})")
            continue
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df["Ticker"] = ticker
        df["Name"] = name
        df.index.name = "Date"
        frames.append(df.reset_index())

    combined = pd.concat(frames, ignore_index=True)
    combined["Date"] = pd.to_datetime(combined["Date"])
    return combined


def compute_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Compute daily log returns for each ticker."""
    import numpy as np
    df = df.sort_values(["Ticker", "Date"])
    df["LogReturn"] = df.groupby("Ticker")["Close"].transform(
        lambda x: np.log(x / x.shift(1))
    )
    df["PctReturn"] = df.groupby("Ticker")["Close"].transform(
        lambda x: x.pct_change()
    )
    return df


def save_to_sqlite(df: pd.DataFrame, events: list[dict]):
    """Persist data to SQLite for SQL-based analysis showcase."""
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    df_sql = df.copy()
    df_sql["Date"] = df_sql["Date"].dt.strftime("%Y-%m-%d")
    df_sql.to_sql("stock_prices", conn, if_exists="replace", index=False)

    events_df = pd.DataFrame(events)
    events_df.to_sql("tariff_events", conn, if_exists="replace", index=False)

    group_rows = []
    for group_name, tickers in TICKERS.items():
        for name, ticker in tickers.items():
            group_rows.append({"group_name": group_name, "name": name, "ticker": ticker})
    pd.DataFrame(group_rows).to_sql("ticker_groups", conn, if_exists="replace", index=False)

    conn.close()
    print(f"  Saved to {DB_PATH}")


def save_to_csv(df: pd.DataFrame):
    """Also save a CSV for easy inspection."""
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "stock_prices.csv")
    df.to_csv(path, index=False)
    print(f"  Saved to {path}")


def run():
    print("=== Fetching stock data ===")
    df = fetch_all_data()
    print(f"  Total rows: {len(df)}")

    print("\n=== Computing returns ===")
    df = compute_returns(df)

    print("\n=== Saving data ===")
    save_to_csv(df)
    save_to_sqlite(df, TARIFF_EVENTS)

    print("\n=== Done ===")
    return df


if __name__ == "__main__":
    run()
