# data_analysis.py
"""
Data analysis helper for IMC Prosperity 4 backtester.

This script demonstrates how to explore the day‑wise CSV files that are shipped
with the repository (prices and trades). It does **not** require any trading
logic (trade.py) – you can run it independently to understand the structure of
the data before writing your own strategy.

Usage:
    python data_analysis.py [round] [day]

If no arguments are supplied the script will iterate over all available days
for the specified round (default: round 0) and print a concise summary.
"""

import argparse
import os
import pandas as pd
import matplotlib.pyplot as plt

# Base directory where the resource CSVs are stored
BASE_RESOURCES = os.path.join(os.path.dirname(__file__), "prosperity4bt", "resources")

def list_available_days(round_num: int):
    """Return a sorted list of day identifiers (e.g. -2, -1, 0, 1) for the given round."""
    round_dir = os.path.join(BASE_RESOURCES, f"round{round_num}")
    if not os.path.isdir(round_dir):
        raise FileNotFoundError(f"Round directory not found: {round_dir}")
    # Files are named like prices_round_0_day_-1.csv
    days = set()
    for fname in os.listdir(round_dir):
        if fname.startswith("prices_round") and fname.endswith(".csv"):
            # Extract the day part
            parts = fname.split("_")
            # ..._day_-1.csv -> parts[-1] is "-1.csv"
            day_str = parts[-1].replace(".csv", "")
            days.add(int(day_str))
    return sorted(days)

def load_prices(round_num: int, day: int):
    path = os.path.join(BASE_RESOURCES, f"round{round_num}", f"prices_round_{round_num}_day_{day}.csv")
    return pd.read_csv(path, sep=';')

def load_trades(round_num: int, day: int):
    path = os.path.join(BASE_RESOURCES, f"round{round_num}", f"trades_round_{round_num}_day_{day}.csv")
    return pd.read_csv(path, sep=';')

def summarize_day(round_num: int, day: int, plot: bool = False):
    prices = load_prices(round_num, day)
    trades = load_trades(round_num, day)
    print(f"=== Round {round_num} – Day {day} ===")
    print(f"Prices rows: {len(prices)} | Columns: {list(prices.columns)}")
    print(f"Trades rows: {len(trades)} | Columns: {list(trades.columns)}")
    # Basic statistics
    print("Price stats (mid price column if present):")
    price_cols = [c for c in prices.columns if "price" in c.lower()]
    if price_cols:
        for col in price_cols:
            print(f"  {col}: min={prices[col].min():.2f}, max={prices[col].max():.2f}, mean={prices[col].mean():.2f}")
    else:
        print("  No explicit price column detected.")
    print("Trade stats (quantity & price if present):")
    if "quantity" in trades.columns:
        print(f"  Total quantity traded: {trades['quantity'].sum()}")
    if "price" in trades.columns:
        print(f"  Trade price range: {trades['price'].min():.2f} – {trades['price'].max():.2f}")
    if plot:
        # Simple line plot of the first price column over time index
        if price_cols:
            plt.figure(figsize=(8, 4))
            plt.plot(prices[price_cols[0]])
            plt.title(f"Round {round_num} Day {day} – {price_cols[0]}")
            plt.xlabel("Row index")
            plt.ylabel(price_cols[0])
            plt.tight_layout()
            plt.show()

def main():
    parser = argparse.ArgumentParser(description="Explore Prosperity 4 day‑wise data.")
    parser.add_argument("round", type=int, nargs="?", default=0, help="Round number (0, 1, 2 …)")
    parser.add_argument("day", type=int, nargs="?", help="Specific day to analyze. If omitted, all days are processed.")
    parser.add_argument("--plot", action="store_true", help="Show a quick price plot for each day.")
    args = parser.parse_args()

    if args.day is not None:
        summarize_day(args.round, args.day, plot=args.plot)
    else:
        days = list_available_days(args.round)
        for d in days:
            summarize_day(args.round, d, plot=args.plot)

if __name__ == "__main__":
    main()
