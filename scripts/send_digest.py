"""Send today's digest to Discord. A digest is sent only once.

If a send stops halfway (Discord timed out on 30 Nov 2026), the next run posts only the
messages Discord has not accepted yet.

Usage: uv run scripts/send_digest.py
The channel is the one behind DISCORD_WEBHOOK_URL in the .env file.
"""

import json
import sys
from contextlib import closing
from datetime import date

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import (
    digest_was_sent,
    mark_digest_sent,
    posted_count,
    save_posted_message,
)
from ai_workspace.digest.deliver import send_to_discord

today = date.today().isoformat()
path = config.DIGEST_DIR / f"{today}.json"
if not path.exists():
    sys.exit(f"There is no digest for {today} yet. Run scripts/build_digest.py first.")

with closing(open_database(config.DATABASE_PATH)) as database:
    if digest_was_sent(database, today):
        print(f"The digest for {today} was already sent.")
    else:
        messages = json.loads(path.read_text(encoding="utf-8"))
        start = posted_count(database, today)
        waiting = messages[start:]
        for position, message_id in enumerate(send_to_discord(waiting), start):
            save_posted_message(database, today, position, message_id)
        mark_digest_sent(database, today)
        resumed = f", resumed after message {start}" if start else ""
        print(f"Digest for {today} sent to Discord. Messages: {len(messages)}{resumed}")
