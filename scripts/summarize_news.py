"""Have the local model summarize each recent post that has no summary yet.

Usage: uv run scripts/summarize_news.py
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.summarize import summarize_news

written = 0
with closing(open_database(config.DATABASE_PATH)) as database:
    for article, summary in summarize_news(database):
        written += 1
        print(f"{article.source}: {article.title}\n  {summary}\n", flush=True)

print(f"Summaries written with {config.MODEL}: {written}")
