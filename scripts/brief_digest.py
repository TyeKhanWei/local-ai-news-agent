"""Have the local model pick today's top stories and write a short overview of the day.

Usage: uv run scripts/brief_digest.py
"""

from contextlib import closing
from datetime import date

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.brief import make_brief

with closing(open_database(config.DATABASE_PATH)) as database:
    overview, top = make_brief(database, date.today().isoformat())

print(f"Today in AI:\n{overview}\n\nTop stories:")
for rank, (article, _) in enumerate(top, 1):
    print(f"{rank}. {article.source}: {article.title}")
