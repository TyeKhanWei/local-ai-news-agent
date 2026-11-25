"""Fetch new posts from every news source and save them in the database.

Usage: uv run scripts/fetch_news.py
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.fetch import fetch_news

with closing(open_database(config.DATABASE_PATH)) as database:
    results = fetch_news(database)

for result in results:
    if result.error:
        print(f"{result.name:26} FAILED  {result.error}")
    else:
        print(f"{result.name:26} {result.found:5} found {result.new:5} new")

saved = sum(result.new for result in results)
failed = sum(1 for result in results if result.error)
print(f"\n{saved} new articles saved. {failed} of {len(results)} sources failed.")
