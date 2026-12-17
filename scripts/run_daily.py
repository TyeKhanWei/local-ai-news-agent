"""Run the digest and then the stock report once a day, each sent to Discord.

Topics come first, from the small topic model, which is unloaded before the chat model
summarizes, so the two are never in memory together and the chat model loads once.

Then it indexes the new articles, so Kopi can find them by meaning. That comes last,
after the chat model is unloaded, so only one model is in memory at a time and the
digest is never late because of it.

The stock report comes after that: prices, headlines, the report, the send. It has
its own record of being sent, so if it fails, the next hour tries only the report.

The schedule starts this every hour. It does nothing before the earliest hour in
the settings, and nothing once both have been sent.

Usage: uv run scripts/run_daily.py
"""

import runpy
from contextlib import closing
from datetime import datetime
from pathlib import Path

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import digest_was_sent
from ai_workspace.core.storage.stocks import stock_report_was_sent

DIGEST_STEPS = (
    "fetch_news.py",
    "label_topics.py",
    "summarize_news.py",
    "brief_digest.py",
    "build_digest.py",
    "send_digest.py",
)
STOCK_STEPS = (
    "fetch_prices.py",
    "fetch_stock_news.py",
    "stock_report.py",
    "send_stock_report.py",
)


def run(step: str) -> None:
    runpy.run_path(str(Path(__file__).with_name(step)), run_name="__main__")


now = datetime.now()
with closing(open_database(config.DATABASE_PATH)) as database:
    digest_sent = digest_was_sent(database, now.date().isoformat())
    stocks_sent = stock_report_was_sent(database, now.date().isoformat())

if now.hour < config.DIGEST_EARLIEST_HOUR:
    print(
        f"{now:%Y-%m-%d %H:%M} too early: the digest goes out from {config.DIGEST_EARLIEST_HOUR}:00"
    )
elif digest_sent and stocks_sent:
    print(f"{now:%Y-%m-%d %H:%M} today's digest and stock report were already sent")
else:
    if not digest_sent:
        print(f"{now:%Y-%m-%d %H:%M} running the digest")
        for step in DIGEST_STEPS:
            run(step)
        llm.unload()  # free the model's memory now instead of five minutes later
        run("index_news.py")
    if not stocks_sent:
        print(f"{now:%Y-%m-%d %H:%M} running the stock report")
        for step in STOCK_STEPS:
            run(step)
