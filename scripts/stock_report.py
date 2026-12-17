"""Write today's stock report from the saved prices and headlines.

Usage: uv run scripts/stock_report.py
Run fetch_prices.py and fetch_stock_news.py first, and train_sentiment.py once for the
headline mood. The report goes to data/reports/ as Markdown, and as the Discord
messages that send_stock_report.py posts.
"""

import json
from contextlib import closing
from datetime import date

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.stocks.report import discord_messages, render_report, report_rows
from ai_workspace.stocks.sentiment import embed_headlines, teacher_examples, train

today = date.today().isoformat()
with closing(open_database(config.DATABASE_PATH)) as database:
    embed_headlines(
        database
    )  # new headlines need a vector before their mood is counted
    llm.unload(config.EMBED_MODEL)
    examples = teacher_examples(database)
    centroids = train(examples["train"] + examples["test"])
    rows = report_rows(database, today, centroids)
llm.unload()  # the summaries are done: free the model's memory now

config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
text = render_report(today, rows)
path = config.REPORTS_DIR / f"{today}-stocks.md"
path.write_text(text, encoding="utf-8")
messages = discord_messages(today, rows)
(config.REPORTS_DIR / f"{today}-stocks.json").write_text(
    json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(text)
print(f"Saved to {path}")
