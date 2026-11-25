"""Cut every saved article into chunks and embed them, so the news can be searched by meaning.

Usage: uv run scripts/index_news.py
Articles already indexed with the embedding model in core/config.py are skipped.
"""

import time
from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.rag.chunks import index_articles

start = time.perf_counter()
articles = chunks = 0
with closing(open_database(config.DATABASE_PATH)) as database:
    for _, count in index_articles(database):
        articles += 1
        chunks += count
        if articles % 50 == 0:
            print(f"{articles} articles so far", flush=True)

seconds = time.perf_counter() - start
print(
    f"Indexed {articles} articles as {chunks} chunks with {config.EMBED_MODEL} in {seconds:.0f} s"
)
