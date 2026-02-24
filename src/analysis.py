"""
Core analysis: event study, abnormal returns, volatility, differential impact,
and SQL-based queries to showcase SQL skills.
"""

import sqlite3
import numpy as np
import pandas as pd
from scipy import stats
from .data_fetch import DB_PATH, TICKERS, TARIFF_EVENTS


def load_from_db() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    conn = sqlite3.connect(DB_PATH)
    prices = pd.read_sql("SELECT * FROM stock_prices", conn, parse_dates=["Date"])
    events = pd.read_sql("SELECT * FROM tariff_events", conn, parse_dates=["date"])
    groups = pd.read_sql("SELECT * FROM ticker_groups", conn)
    conn.close()
    return prices, events, groups


def sql_event_window_returns(event_date: str, window: int = 5) -> pd.DataFrame:
    """
    SQL query: for each ticker, compute cumulative return in a [-window, +window]
    trading-day window around an event date.
    """
    conn = sqlite3.connect(DB_PATH)
    query = f"""
    WITH ranked AS (
        SELECT
            sp.Name,
            sp.Ticker,
            sp.Date,
            sp.Close,
            sp.LogReturn,
            tg.group_name,
            ROW_NUMBER() OVER (PARTITION BY sp.Ticker ORDER BY sp.Date) AS rn
        FROM stock_prices sp
        JOIN ticker_groups tg ON sp.Ticker = tg.ticker
    ),
    event_anchor AS (
        SELECT Ticker, rn AS event_rn
        FROM ranked
        WHERE Date = (
            SELECT MIN(Date) FROM stock_prices WHERE Date >= '{event_date}'
        )
    )
    SELECT
        r.Name,
        r.Ticker,
        r.group_name,
        r.Date,
        r.Close,
        r.LogReturn,
        (r.rn - ea.event_rn) AS days_from_event
    FROM ranked r
    JOIN event_anchor ea ON r.Ticker = ea.Ticker
    WHERE r.rn BETWEEN ea.event_rn - {window} AND ea.event_rn + {window}
    ORDER BY r.Ticker, r.Date
    """
    df = pd.read_sql(query, conn, parse_dates=["Date"])
    conn.close()
    return df


def sql_group_avg_returns_around_events() -> pd.DataFrame:
    """
    SQL query: average return for asia_exposed vs us_domestic groups
    on each tariff event day and the day after.
    """
    conn = sqlite3.connect(DB_PATH)
    event_dates = "', '".join(e["date"] for e in TARIFF_EVENTS)

    query = f"""
    SELECT
        tg.group_name,
        te.label AS event_label,
        te.date AS event_date,
        AVG(sp.PctReturn) AS avg_pct_return,
        AVG(sp.LogReturn) AS avg_log_return,
        COUNT(*) AS n_tickers
    FROM stock_prices sp
    JOIN ticker_groups tg ON sp.Ticker = tg.ticker
    JOIN tariff_events te
    WHERE sp.Date BETWEEN te.date AND DATE(te.date, '+1 day')
      AND tg.group_name IN ('asia_exposed', 'us_domestic')
    GROUP BY tg.group_name, te.label, te.date
    HAVING COUNT(*) >= 1
    ORDER BY te.date, tg.group_name
    """
    df = pd.read_sql(query, conn, parse_dates=["event_date"])
    conn.close()
    return df


def compute_abnormal_returns(
    prices: pd.DataFrame, groups: pd.DataFrame,
    benchmark_ticker: str = "^GSPC",
    estimation_days: int = 60,
) -> pd.DataFrame:
    """
    Market-model abnormal returns.
    Estimate beta over a pre-event window, then AR = R_stock - (alpha + beta * R_market).
    """
    merged = prices.merge(groups, left_on="Ticker", right_on="ticker", how="left")
    bench = prices[prices["Ticker"] == benchmark_ticker][["Date", "LogReturn"]].rename(
        columns={"LogReturn": "MktReturn"}
    )
    merged = merged.merge(bench, on="Date", how="left")
    merged = merged.sort_values(["Ticker", "Date"]).dropna(subset=["LogReturn", "MktReturn"])

    results = []
    for event in TARIFF_EVENTS:
        event_date = pd.Timestamp(event["date"])
        est_end = event_date - pd.Timedelta(days=1)
        est_start = est_end - pd.Timedelta(days=estimation_days * 1.8)

        for _, row in groups[groups["group_name"].isin(["asia_exposed", "us_domestic"])].iterrows():
            tk = row["ticker"]
            tk_data = merged[merged["Ticker"] == tk].copy()

            est_window = tk_data[(tk_data["Date"] >= est_start) & (tk_data["Date"] <= est_end)]
            if len(est_window) < 30:
                continue
            slope, intercept, _, _, _ = stats.linregress(est_window["MktReturn"], est_window["LogReturn"])

            event_window = tk_data[
                (tk_data["Date"] >= event_date - pd.Timedelta(days=7))
                & (tk_data["Date"] <= event_date + pd.Timedelta(days=14))
            ].copy()
            event_window["ExpectedReturn"] = intercept + slope * event_window["MktReturn"]
            event_window["AbnormalReturn"] = event_window["LogReturn"] - event_window["ExpectedReturn"]
            event_window["Event"] = event["label"]
            event_window["EventDate"] = event_date
            event_window["Beta"] = slope
            event_window["Alpha"] = intercept
            results.append(event_window)

    return pd.concat(results, ignore_index=True) if results else pd.DataFrame()


def compute_car(ar_df: pd.DataFrame) -> pd.DataFrame:
    """Cumulative Abnormal Returns by group around each event."""
    name_col = "name_x" if "name_x" in ar_df.columns else "Name"
    ar_df = ar_df.sort_values(["Event", "group_name", name_col, "Date"])
    car_rows = []
    for (event, group), gdf in ar_df.groupby(["Event", "group_name"]):
        event_date = gdf["EventDate"].iloc[0]
        for name, ndf in gdf.groupby(name_col):
            ndf = ndf.sort_values("Date")
            ndf["DaysFromEvent"] = (ndf["Date"] - event_date).dt.days
            ndf["CAR"] = ndf["AbnormalReturn"].cumsum()
            for _, r in ndf.iterrows():
                car_rows.append({
                    "Event": event, "Group": group, "Name": name,
                    "Date": r["Date"], "DaysFromEvent": r["DaysFromEvent"],
                    "AR": r["AbnormalReturn"], "CAR": r["CAR"],
                })
    return pd.DataFrame(car_rows)


def rolling_volatility(prices: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Compute rolling annualized volatility for each ticker."""
    frames = []
    for ticker in prices["Ticker"].unique():
        tk = prices[prices["Ticker"] == ticker].sort_values("Date").copy()
        tk["RollingVol"] = tk["LogReturn"].rolling(window).std() * np.sqrt(252)
        frames.append(tk)
    return pd.concat(frames, ignore_index=True)


def volume_analysis(prices: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Normalized volume (relative to 60-day rolling average) by group."""
    merged = prices.merge(groups, left_on="Ticker", right_on="ticker", how="inner")
    merged = merged.sort_values(["Ticker", "Date"])
    merged["VolMA60"] = merged.groupby("Ticker")["Volume"].transform(
        lambda x: x.rolling(60, min_periods=20).mean()
    )
    merged["NormVolume"] = merged["Volume"] / merged["VolMA60"]
    return merged


def differential_test(ar_df: pd.DataFrame) -> pd.DataFrame:
    """T-test: is the mean AR significantly different between asia_exposed and us_domestic?"""
    results = []
    for event in ar_df["Event"].unique():
        edf = ar_df[ar_df["Event"] == event]
        event_date = edf["EventDate"].iloc[0]
        close_window = edf[
            (edf["Date"] >= event_date) & (edf["Date"] <= event_date + pd.Timedelta(days=3))
        ]
        asia = close_window[close_window["group_name"] == "asia_exposed"]["AbnormalReturn"].dropna()
        us = close_window[close_window["group_name"] == "us_domestic"]["AbnormalReturn"].dropna()
        if len(asia) >= 2 and len(us) >= 2:
            t_stat, p_val = stats.ttest_ind(asia, us, equal_var=False)
            results.append({
                "Event": event, "Asia_Mean_AR": asia.mean(), "US_Mean_AR": us.mean(),
                "Diff": asia.mean() - us.mean(), "t_stat": t_stat, "p_value": p_val,
                "Significant_5pct": p_val < 0.05,
            })
    return pd.DataFrame(results)


def run_full_analysis() -> dict:
    print("=== Loading data from SQLite ===")
    prices, events, groups = load_from_db()

    print("\n=== SQL: Group average returns around events ===")
    group_returns = sql_group_avg_returns_around_events()
    print(group_returns.to_string(index=False))

    print("\n=== Computing abnormal returns (market model) ===")
    ar_df = compute_abnormal_returns(prices, groups)

    print("\n=== Computing CAR ===")
    car_df = compute_car(ar_df) if not ar_df.empty else pd.DataFrame()

    print("\n=== Differential t-tests ===")
    diff_tests = differential_test(ar_df) if not ar_df.empty else pd.DataFrame()
    if not diff_tests.empty:
        print(diff_tests.to_string(index=False))

    print("\n=== Rolling volatility ===")
    vol_df = rolling_volatility(prices)

    print("\n=== Volume analysis ===")
    volume_df = volume_analysis(prices, groups)

    return {
        "prices": prices, "events": events, "groups": groups,
        "group_returns": group_returns, "ar_df": ar_df, "car_df": car_df,
        "diff_tests": diff_tests, "vol_df": vol_df, "volume_df": volume_df,
    }


if __name__ == "__main__":
    run_full_analysis()
