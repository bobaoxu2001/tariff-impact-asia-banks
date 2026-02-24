# Trump Tariff Escalation: Impact on Asia-Exposed vs US Domestic Banks

An event-study analysis examining how the 2025–2026 Trump tariff cycle differentially impacted Asia-exposed banks (HSBC, Standard Chartered, DBS) versus US domestic banks (JPMorgan, BofA, Wells Fargo, Citigroup).

**Author:** Ao Xu | **Date:** February 2026

## Key Findings

| Event | Asia-Exposed AR | US Domestic AR | Differential |
|-------|----------------|---------------|-------------|
| Liberation Day (Apr 2) | -3.29% | -1.70% | -1.59% |
| China 145% (Apr 9) | -1.47% | -2.05% | +0.58% |
| **90-day pause excl. China (Apr 10)** | **+2.73%** | **-0.58%** | **+3.31%** |
| Geneva Agreement (May 12) | +0.94% | +0.14% | +0.80% |
| Supreme Court IEEPA (Feb 2026) | -1.59% | -0.94% | -0.66% |

The **90-day tariff pause excluding China** produced the most striking divergence — Asia-exposed banks rallied while US domestic banks declined, demonstrating how selective trade policy creates corridor-specific market risk.

## Visualizations

### Stock Price Performance
![Normalized Prices](output/figures/fig1_normalized_prices.png)

### Cumulative Abnormal Returns
![CAR Comparison](output/figures/fig2_car_comparison.png)

### Volatility Dynamics
![Rolling Volatility](output/figures/fig3_volatility.png)

### Event-Day Differential Impact
![Event Bar Chart](output/figures/fig5_event_bar.png)

## Technical Stack

- **Data Source:** Yahoo Finance API (yfinance) — real market data, no manual files
- **Storage:** SQLite with SQL-based analysis queries
- **Analysis:** Market-model event study, Welch's t-test, rolling volatility, normalized volume
- **Visualization:** matplotlib, seaborn
- **Report:** ReportLab PDF generation (3-page report in `report/`)
- **Language:** Python 3.11+

## Project Structure

```
tariff-impact-asia-banks/
├── main.py                  # Full pipeline: fetch → analyze → visualize → report
├── requirements.txt
├── src/
│   ├── data_fetch.py        # yfinance API data fetching + SQLite storage
│   ├── analysis.py          # Event study, abnormal returns, t-tests, volatility
│   ├── visualize.py         # Publication-quality chart generation
│   └── report.py            # 3-page PDF report generation
├── data/                    # SQLite DB + CSV (generated)
├── output/figures/          # All 5 charts (generated)
└── report/                  # PDF report (generated)
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run full pipeline (fetches live data)
python main.py

# Re-run analysis only (skip data fetch)
python main.py --skip-fetch
```

## Methodology

1. **Data Collection:** Daily OHLCV data for 10 securities (Jan 2025 – Feb 2026) via yfinance API
2. **Event Identification:** 6 key tariff events from Liberation Day through Supreme Court ruling
3. **Abnormal Returns:** Market model (OLS regression on S&P 500) with 60-day estimation window
4. **Statistical Testing:** Welch's t-test for differential abnormal returns between groups
5. **Volatility Analysis:** 20-day rolling annualized standard deviation
6. **Volume Analysis:** Normalized volume relative to 60-day moving average

## Tariff Event Timeline

| Date | Event | Description |
|------|-------|-------------|
| Apr 2, 2025 | Liberation Day | 10% baseline + country-specific reciprocal tariffs |
| Apr 9, 2025 | China 145% | Tariffs on China escalated to 145% |
| Apr 10, 2025 | 90-day pause | Pause for most countries, **China excluded** |
| May 12, 2025 | Geneva Agreement | US-China temporary tariff reduction (90 days) |
| Aug 12, 2025 | Truce expires | Geneva agreement window closes |
| Feb 7, 2026 | Supreme Court | IEEPA tariff authority struck down |

## SQL Showcase

Data is stored in SQLite (`data/stocks.db`) with three tables: `stock_prices`, `tariff_events`, and `ticker_groups`. The analysis module includes SQL-based queries for event-window returns and group aggregations, demonstrating proficiency with JOIN, GROUP BY, window functions, and CTEs.
