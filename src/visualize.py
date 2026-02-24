"""
Visualization module: generate publication-quality charts for the PDF report.
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import pandas as pd
import numpy as np
import os

from .data_fetch import TARIFF_EVENTS, TICKERS

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output", "figures")
os.makedirs(OUTPUT_DIR, exist_ok=True)

ASIA_COLOR = "#D4213D"
US_COLOR = "#1A5276"
BENCH_COLOR = "#7D8C8E"
EVENT_COLOR = "#E67E22"

sns.set_theme(style="whitegrid", font_scale=1.05)
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "font.family": "sans-serif",
})


def _add_event_lines(ax, date_range=None):
    for event in TARIFF_EVENTS:
        edate = pd.Timestamp(event["date"])
        if date_range and (edate < date_range[0] or edate > date_range[1]):
            continue
        ax.axvline(edate, color=EVENT_COLOR, alpha=0.5, linestyle="--", linewidth=0.8)


def fig1_normalized_prices(prices: pd.DataFrame, groups: pd.DataFrame):
    """Figure 1: Normalized stock prices (base 100) for both groups + event lines."""
    merged = prices.merge(groups, left_on="Ticker", right_on="ticker", how="inner")
    merged = merged[merged["group_name"].isin(["asia_exposed", "us_domestic"])]
    merged = merged.sort_values(["Ticker", "Date"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)

    for ax, (gname, color, title) in zip(axes, [
        ("asia_exposed", ASIA_COLOR, "Asia-Exposed Banks"),
        ("us_domestic", US_COLOR, "US Domestic Banks"),
    ]):
        gdf = merged[merged["group_name"] == gname]
        for name in gdf["Name"].unique():
            ndf = gdf[gdf["Name"] == name].copy()
            ndf["Norm"] = ndf["Close"] / ndf["Close"].iloc[0] * 100
            ax.plot(ndf["Date"], ndf["Norm"], label=name, linewidth=1.3)
        _add_event_lines(ax)
        ax.set_title(title, fontweight="bold")
        ax.set_ylabel("Normalized Price (Base = 100)")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
        ax.legend(fontsize=8, loc="upper left")

    fig.suptitle("Stock Price Performance: Asia-Exposed vs US Domestic Banks\n(Jan 2025 – Feb 2026)",
                 fontweight="bold", fontsize=13, y=1.02)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "fig1_normalized_prices.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"  Saved {path}")
    return path


def fig2_car_comparison(car_df: pd.DataFrame):
    """Figure 2: CAR around key events, asia vs us domestic average."""
    if car_df.empty:
        print("  Skipping fig2: no CAR data")
        return None
    top_events = ["Liberation Day tariffs announced", "China tariffs hit 145%",
                  "Supreme Court strikes IEEPA tariffs"]
    plot_events = [e for e in top_events if e in car_df["Event"].unique()]
    if not plot_events:
        plot_events = car_df["Event"].unique()[:3]

    n = len(plot_events)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4.5), sharey=True)
    if n == 1:
        axes = [axes]

    for ax, event in zip(axes, plot_events):
        edf = car_df[car_df["Event"] == event]
        for group, color, label in [
            ("asia_exposed", ASIA_COLOR, "Asia-Exposed"),
            ("us_domestic", US_COLOR, "US Domestic"),
        ]:
            gdf = edf[edf["Group"] == group]
            avg_car = gdf.groupby("DaysFromEvent")["CAR"].mean().sort_index()
            ax.plot(avg_car.index, avg_car.values * 100, color=color,
                    label=label, linewidth=2)
            se = gdf.groupby("DaysFromEvent")["CAR"].sem().sort_index()
            ax.fill_between(avg_car.index,
                            (avg_car - 1.96 * se).values * 100,
                            (avg_car + 1.96 * se).values * 100,
                            alpha=0.15, color=color)
        ax.axvline(0, color="black", linewidth=0.8, linestyle="-")
        ax.axhline(0, color="grey", linewidth=0.5, linestyle="-")
        short_label = event[:35] + "..." if len(event) > 35 else event
        ax.set_title(short_label, fontsize=10, fontweight="bold")
        ax.set_xlabel("Trading Days from Event")
        ax.set_ylabel("Cumulative Abnormal Return (%)")
        ax.legend(fontsize=8)

    fig.suptitle("Cumulative Abnormal Returns: Asia-Exposed vs US Domestic Banks",
                 fontweight="bold", fontsize=12, y=1.03)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "fig2_car_comparison.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"  Saved {path}")
    return path


def fig3_volatility(vol_df: pd.DataFrame, groups: pd.DataFrame):
    """Figure 3: Rolling 20-day annualized volatility comparison."""
    merged = vol_df.merge(groups, left_on="Ticker", right_on="ticker", how="inner")
    merged = merged[merged["group_name"].isin(["asia_exposed", "us_domestic"])]

    fig, ax = plt.subplots(figsize=(12, 4.5))

    for gname, color, label in [
        ("asia_exposed", ASIA_COLOR, "Asia-Exposed (avg)"),
        ("us_domestic", US_COLOR, "US Domestic (avg)"),
    ]:
        gdf = merged[merged["group_name"] == gname]
        avg_vol = gdf.groupby("Date")["RollingVol"].mean().dropna()
        ax.plot(avg_vol.index, avg_vol.values * 100, color=color, label=label, linewidth=1.5)

    _add_event_lines(ax)
    ax.set_title("20-Day Rolling Annualized Volatility: Asia-Exposed vs US Domestic Banks",
                 fontweight="bold")
    ax.set_ylabel("Volatility (%)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.legend()
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "fig3_volatility.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"  Saved {path}")
    return path


def fig4_volume_spikes(volume_df: pd.DataFrame):
    """Figure 4: Normalized volume around tariff events."""
    vdf = volume_df[volume_df["group_name"].isin(["asia_exposed", "us_domestic"])].copy()
    fig, ax = plt.subplots(figsize=(12, 4.5))

    for gname, color, label in [
        ("asia_exposed", ASIA_COLOR, "Asia-Exposed (avg)"),
        ("us_domestic", US_COLOR, "US Domestic (avg)"),
    ]:
        gdf = vdf[vdf["group_name"] == gname]
        avg_nv = gdf.groupby("Date")["NormVolume"].mean().dropna()
        ax.plot(avg_nv.index, avg_nv.values, color=color, label=label, linewidth=1.2, alpha=0.8)

    ax.axhline(1.0, color="grey", linewidth=0.8, linestyle="--", label="60-day average")
    _add_event_lines(ax)
    ax.set_title("Normalized Trading Volume (vs 60-Day Moving Average)",
                 fontweight="bold")
    ax.set_ylabel("Volume / 60-Day MA")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.legend(fontsize=8)
    ax.set_ylim(0, 5)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "fig4_volume_spikes.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"  Saved {path}")
    return path


def fig5_event_bar_chart(diff_tests: pd.DataFrame):
    """Figure 5: Bar chart of differential abnormal returns with significance stars."""
    if diff_tests.empty:
        print("  Skipping fig5: no diff test data")
        return None

    fig, ax = plt.subplots(figsize=(10, 4.5))
    x = np.arange(len(diff_tests))
    width = 0.35

    bars_asia = ax.bar(x - width / 2, diff_tests["Asia_Mean_AR"] * 100,
                       width, label="Asia-Exposed", color=ASIA_COLOR, alpha=0.85)
    bars_us = ax.bar(x + width / 2, diff_tests["US_Mean_AR"] * 100,
                     width, label="US Domestic", color=US_COLOR, alpha=0.85)

    for i, row in diff_tests.iterrows():
        if row["Significant_5pct"]:
            max_val = max(abs(row["Asia_Mean_AR"]), abs(row["US_Mean_AR"])) * 100
            ax.text(i, max_val + 0.15, "***", ha="center", fontsize=10, color=EVENT_COLOR)

    labels = [e[:25] + "..." if len(e) > 25 else e for e in diff_tests["Event"]]
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Mean Abnormal Return (%)")
    ax.set_title("Differential Impact: Mean Abnormal Returns on Event Days",
                 fontweight="bold")
    ax.legend()
    ax.axhline(0, color="grey", linewidth=0.5)
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "fig5_event_bar.png")
    fig.savefig(path)
    plt.close(fig)
    print(f"  Saved {path}")
    return path


def generate_all(results: dict) -> list[str]:
    """Generate all figures and return list of paths."""
    print("\n=== Generating figures ===")
    paths = []
    paths.append(fig1_normalized_prices(results["prices"], results["groups"]))
    paths.append(fig2_car_comparison(results["car_df"]))
    paths.append(fig3_volatility(results["vol_df"], results["groups"]))
    paths.append(fig4_volume_spikes(results["volume_df"]))
    paths.append(fig5_event_bar_chart(results["diff_tests"]))
    return [p for p in paths if p]
