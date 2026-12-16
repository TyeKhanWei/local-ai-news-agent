"""Run the whole digest once a day: fetch, label, summarize, brief, build, send.

Topics come first, from the small topic model, which is unloaded before the chat model
summarizes, so the two are never in memory together and the chat model loads once.

Then it indexes the new articles, so Kopi can find them by meaning. That comes last,
after the chat model is unloaded, so only one model is in memory at a time and the
digest is never late because of it.

The schedule starts this every hour. It does nothing before the earliest hour in
the settings, and nothing once the day's digest has been sent.

Usage: uv run scripts/run_daily.py
"""

import runpy
from contextlib import closing
from datetime import datetime
from pathlib import Path

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import digest_was_sent

STEPS = (
    "fetch_news.py",
    "label_topics.py",
    "summarize_news.py",
    "brief_digest.py",
    "build_digest.py",
    "send_digest.py",
)

now = datetime.now()
with closing(open_database(config.DATABASE_PATH)) as database:
    already_sent = digest_was_sent(database, now.date().isoformat())

if now.hour < config.DIGEST_EARLIEST_HOUR:
    print(
        f"{now:%Y-%m-%d %H:%M} too early: the digest goes out from {config.DIGEST_EARLIEST_HOUR}:00"
    )
elif already_sent:
    print(f"{now:%Y-%m-%d %H:%M} today's digest was already sent")
else:
    print(f"{now:%Y-%m-%d %H:%M} running the digest")
    for step in STEPS:
        runpy.run_path(str(Path(__file__).with_name(step)), run_name="__main__")
    llm.unload()  # free the model's memory now instead of five minutes later
    runpy.run_path(str(Path(__file__).with_name("index_news.py")), run_name="__main__")
