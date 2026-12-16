"""Read this week's news headlines for each stock on the watchlist and save the new ones.

Usage: uv run scripts/fetch_stock_news.py
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.stocks.news import fetch_stock_news

with closing(open_database(config.DATABASE_PATH)) as database:
    results = fetch_stock_news(database)

for result in results:
    if result.error:
        print(f"{result.symbol:6} FAILED  {result.error}")
    else:
        print(f"{result.symbol:6} {result.found:4} found {result.new:4} new")
