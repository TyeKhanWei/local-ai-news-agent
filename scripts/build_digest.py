"""Write today's digest as Discord messages: the overview, the top stories, then the rest by topic.

Usage: uv run scripts/build_digest.py
"""

import json
from contextlib import closing
from datetime import date

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.compose import build_digest

today = date.today().isoformat()
with closing(open_database(config.DATABASE_PATH)) as database:
    digest = build_digest(database, today)

config.DIGEST_DIR.mkdir(parents=True, exist_ok=True)
path = config.DIGEST_DIR / f"{today}.json"
path.write_text(json.dumps(digest, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Digest written to {path}")
