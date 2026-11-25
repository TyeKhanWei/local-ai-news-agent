"""Send today's digest to Discord. A digest is sent only once.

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
    save_digest_message,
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
        ids = send_to_discord(messages)
        mark_digest_sent(database, today)
        # Each top story is a message with one card. Remember which message is which
        # article, so a 👍 or 👎 under it can rate that article.
        for message, message_id in zip(messages, ids, strict=True):
            for card in message.get("embeds", []):
                save_digest_message(database, message_id, card["url"])
        print(f"Digest for {today} sent to Discord. Messages: {len(messages)}")
