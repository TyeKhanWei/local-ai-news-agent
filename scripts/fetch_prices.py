"""Download a year of daily closing prices for the watchlist and print each stock's figures.

Usage: uv run scripts/fetch_prices.py
The watchlist is WATCHLIST in config. Every figure is calculated by code, never by a model.
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.stocks import load_prices
from ai_workspace.stocks.figures import calculate
from ai_workspace.stocks.prices import fetch_prices

with closing(open_database(config.DATABASE_PATH)) as database:
    results = fetch_prices(database)
    for result in results:
        if result.error:
            print(f"{result.symbol:6} FAILED  {result.error}")
            continue
        figures = calculate(result.symbol, load_prices(database, result.symbol))
        print(
            f"{result.symbol:6} {figures.close:9.2f} on {figures.day}"
            f"  day {figures.change_day:+.1f}%  month {figures.change_month:+.1f}%"
            f"  {figures.below_high:.1f}% below the year's high"
        )
