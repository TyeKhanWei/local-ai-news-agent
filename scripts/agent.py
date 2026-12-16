"""Ask the personal agent a question; it answers by using the workspace's own tools.

Usage: uv run scripts/agent.py "What happened with Nvidia this week?"
The agent can read today's digest, search the saved news, read the stock report and
write notes in data/agent/notes. It cannot read or write anything else, run commands,
or reach email or passwords. Each chat is remembered and recalled by meaning later.
This script is where the features meet, so none of them imports another.
"""

import sys
from contextlib import closing
from datetime import UTC, date, datetime

from ai_workspace.agent.loop import ask
from ai_workspace.agent.memory import recall, remember
from ai_workspace.agent.notes import save_note
from ai_workspace.agent.tools import Tool
from ai_workspace.chat.resend import load_digest
from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.compose import digest_text
from ai_workspace.rag.answer import answer
from ai_workspace.stocks.report import latest_report

if len(sys.argv) != 2:
    sys.exit('Usage: uv run scripts/agent.py "your question"')
question = sys.argv[1]

with closing(open_database(config.DATABASE_PATH)) as database:

    def todays_digest() -> str:
        messages = load_digest(config.DIGEST_DIR, None)
        return digest_text(messages) if messages else "No digest has been saved yet."

    def search_news(question: str) -> str:
        return answer(question, database, datetime.now(UTC))

    def stock_report() -> str:
        return (
            latest_report(config.REPORTS_DIR) or "No stock report has been written yet."
        )

    tools = [
        Tool("todays_digest", "Read the newest daily AI news digest: overview, top stories and the rest by topic.", {}, todays_digest),
        Tool("search_news", "Search every saved AI news article by meaning and answer a question with sources.", {"question": "the question to answer from the news"}, search_news),
        Tool("stock_report", "Read the newest stock report on the watchlist: code-calculated figures and news summaries.", {}, stock_report),
        Tool("save_note", "Save a short note for the owner in the agent's notes folder.", {"title": "a short title", "text": "the note"}, save_note),
    ]  # fmt: skip
    memories = recall(database, question)
    llm.unload(config.EMBED_MODEL)
    result = ask(question, tools, memories, date.today())
    remember(database, question, result.answer)
llm.unload()  # one model at a time: free the chat model when the chat is over
llm.unload(config.EMBED_MODEL)  # and the embedder, which saved the chat to memory

print(result.answer)
print(f"\n-# Tools used: {', '.join(result.used) or 'none'}")
