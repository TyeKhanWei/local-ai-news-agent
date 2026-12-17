"""Post today's stock report to Discord. A report is posted only once.

If a send stops halfway, the next run posts only the messages Discord has not
accepted yet, as the digest does.

Usage: uv run scripts/send_stock_report.py
Run stock_report.py first. The channel is the one behind DISCORD_WEBHOOK_URL in .env.
"""

import json
import sys
from contextlib import closing
from datetime import date

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.stocks import (
    mark_stock_report_sent,
    save_stock_report_posted,
    stock_report_posted,
    stock_report_was_sent,
)
from ai_workspace.core.webhook import send_to_discord

today = date.today().isoformat()
path = config.REPORTS_DIR / f"{today}-stocks.json"
if not path.exists():
    sys.exit(
        f"There is no stock report for {today} yet. Run scripts/stock_report.py first."
    )

with closing(open_database(config.DATABASE_PATH)) as database:
    if stock_report_was_sent(database, today):
        print(f"The stock report for {today} was already sent.")
    else:
        messages = json.loads(path.read_text(encoding="utf-8"))
        start = stock_report_posted(database, today)
        for posted, _ in enumerate(send_to_discord(messages[start:]), start + 1):
            save_stock_report_posted(database, today, posted)
        mark_stock_report_sent(database, today)
        resumed = f", resumed after message {start}" if start else ""
        print(
            f"Stock report for {today} sent to Discord. Messages: {len(messages)}{resumed}"
        )
