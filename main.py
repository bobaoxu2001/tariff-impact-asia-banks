#!/usr/bin/env python3
"""
Main pipeline: fetch data → analyze → visualize → generate PDF report.

Usage:
    python main.py              # Run full pipeline
    python main.py --skip-fetch # Skip data fetch (use cached data)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from src.data_fetch import run as fetch_data
from src.analysis import run_full_analysis
from src.visualize import generate_all
from src.report import generate_report


def main():
    skip_fetch = "--skip-fetch" in sys.argv

    if not skip_fetch:
        print("=" * 60)
        print("STEP 1: Fetching real market data from Yahoo Finance")
        print("=" * 60)
        fetch_data()
    else:
        print("Skipping data fetch (using cached data)")

    print("\n" + "=" * 60)
    print("STEP 2: Running analysis")
    print("=" * 60)
    results = run_full_analysis()

    print("\n" + "=" * 60)
    print("STEP 3: Generating visualizations")
    print("=" * 60)
    fig_paths = generate_all(results)
    print(f"  Generated {len(fig_paths)} figures")

    print("\n" + "=" * 60)
    print("STEP 4: Generating PDF report")
    print("=" * 60)
    report_path = generate_report(results)

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print(f"  Report: {report_path}")
    print(f"  Figures: {len(fig_paths)} saved to output/figures/")
    print("=" * 60)


if __name__ == "__main__":
    main()
