"""Write today's stock report from the saved prices and headlines, and save it as Markdown.

Usage: uv run scripts/stock_report.py
Run fetch_prices.py and fetch_stock_news.py first. The report goes to data/reports/.
"""

from contextlib import closing
from datetime import date

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.stocks.report import make_report

today = date.today().isoformat()
with closing(open_database(config.DATABASE_PATH)) as database:
    text = make_report(database, today)
llm.unload()  # the summaries are done: free the model's memory now

config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
path = config.REPORTS_DIR / f"{today}-stocks.md"
path.write_text(text, encoding="utf-8")
print(text)
print(f"Saved to {path}")
