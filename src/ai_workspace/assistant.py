"""Wires the features into the agent's tools: the one module where several features meet.

Features never import each other. The agent runs from two scripts (the terminal and
Kopi in Discord), so its wiring lives here once instead of in both.
"""

import sqlite3
from datetime import datetime

from ai_workspace.agent.loop import ask
from ai_workspace.agent.memory import recall, remember
from ai_workspace.agent.notes import save_note
from ai_workspace.agent.tools import Tool
from ai_workspace.chat.resend import load_digest
from ai_workspace.core import config, llm
from ai_workspace.digest.compose import digest_text
from ai_workspace.rag.answer import answer as news_answer
from ai_workspace.stocks.report import latest_report

SOURCE = "-# ["  # how the news answer starts each source link line


def tools(
    database: sqlite3.Connection, until: datetime, sources: list[str]
) -> list[Tool]:
    """Return the agent's four tools, reading the news published up to `until`.

    Each news search adds its source links to `sources`, so the reply can show them
    whatever the model does with the search result.
    """

    def todays_digest() -> str:
        messages = load_digest(config.DIGEST_DIR, None)
        return digest_text(messages) if messages else "No digest has been saved yet."

    def search_news(question: str) -> str:
        found = news_answer(question, database, until)
        sources.extend(
            line
            for line in found.splitlines()
            if line.startswith(SOURCE) and line not in sources
        )
        return found

    def stock_report() -> str:
        return (
            latest_report(config.REPORTS_DIR) or "No stock report has been written yet."
        )

    return [
        Tool("todays_digest", "Read the newest daily AI news digest: overview, top stories and the rest by topic.", {}, todays_digest),
        Tool("search_news", "Search every saved AI news article by meaning and answer a question with sources.", {"question": "the question to answer from the news"}, search_news),
        Tool("stock_report", "Read the newest stock report on the watchlist: code-calculated figures and news summaries.", {}, stock_report),
        Tool("save_note", "Save a short note for the owner in the agent's notes folder.", {"title": "a short title", "text": "the note"}, save_note),
    ]  # fmt: skip


def answer(question: str, database: sqlite3.Connection, until: datetime) -> str:
    """Answer with the agent, remember the chat, and say which tools it used.

    The embedding model is freed after each use of it, so it is never in memory with
    the chat model for longer than a search.
    """
    memories = recall(database, question)
    llm.unload(config.EMBED_MODEL)
    sources: list[str] = []
    result = ask(
        question, tools(database, until, sources), memories, until.astimezone().date()
    )
    remember(database, question, result.answer)
    llm.unload(config.EMBED_MODEL)
    return "\n".join(
        [result.answer, *sources, f"-# Tools used: {', '.join(result.used) or 'none'}"]
    )
