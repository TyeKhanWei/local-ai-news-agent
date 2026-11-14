"""Write today's digest: the recent posts, grouped by source, each with its summary or teaser.

Usage: uv run scripts/build_digest.py
"""

from contextlib import closing
from datetime import date

from ai_workspace.core import config
from ai_workspace.core.storage import open_database
from ai_workspace.digest.compose import build_digest

today = date.today().isoformat()
with closing(open_database(config.DATABASE_PATH)) as database:
    digest = build_digest(database, today)

config.DIGEST_DIR.mkdir(parents=True, exist_ok=True)
path = config.DIGEST_DIR / f"{today}.md"
path.write_text(digest, encoding="utf-8")
print(f"Digest written to {path}")
