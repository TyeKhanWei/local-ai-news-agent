"""Opens the database and creates its tables."""

import sqlite3
from pathlib import Path

# Every table in the database. An article's web address ties them together.
SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    url TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    published TEXT,
    content TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS summaries (
    url TEXT NOT NULL REFERENCES articles (url),
    model TEXT NOT NULL,
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (url, model)
);
CREATE TABLE IF NOT EXISTS topics (
    url TEXT NOT NULL REFERENCES articles (url),
    model TEXT NOT NULL,
    topic TEXT NOT NULL,
    PRIMARY KEY (url, model)
);
CREATE TABLE IF NOT EXISTS chunks (
    url TEXT NOT NULL REFERENCES articles (url),
    model TEXT NOT NULL,
    number INTEGER NOT NULL,
    text TEXT NOT NULL,
    vector BLOB NOT NULL,
    PRIMARY KEY (url, model, number)
);
CREATE TABLE IF NOT EXISTS digest_items (
    url TEXT PRIMARY KEY REFERENCES articles (url),
    digest_date TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS overviews (
    digest_date TEXT NOT NULL,
    model TEXT NOT NULL,
    overview TEXT NOT NULL,
    PRIMARY KEY (digest_date, model)
);
CREATE TABLE IF NOT EXISTS top_stories (
    digest_date TEXT NOT NULL,
    model TEXT NOT NULL,
    rank INTEGER NOT NULL,
    url TEXT NOT NULL REFERENCES articles (url),
    PRIMARY KEY (digest_date, model, rank)
);
CREATE TABLE IF NOT EXISTS sent_digests (
    digest_date TEXT PRIMARY KEY,
    sent_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS posted_messages (
    digest_date TEXT NOT NULL,
    position INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    PRIMARY KEY (digest_date, position)
);
CREATE TABLE IF NOT EXISTS agent_memories (
    id INTEGER PRIMARY KEY,
    asked_at TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    model TEXT NOT NULL,
    vector BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sent_stock_reports (
    report_date TEXT PRIMARY KEY,
    posted INTEGER NOT NULL,  -- messages Discord has accepted so far
    sent INTEGER NOT NULL DEFAULT 0  -- 1 once every message is posted
);
CREATE TABLE IF NOT EXISTS prices (
    symbol TEXT NOT NULL,
    day TEXT NOT NULL,
    close REAL NOT NULL,
    PRIMARY KEY (symbol, day)
);
CREATE TABLE IF NOT EXISTS stock_news (
    url TEXT NOT NULL,
    symbol TEXT NOT NULL,
    title TEXT NOT NULL,
    published TEXT,
    PRIMARY KEY (url, symbol)
);
CREATE TABLE IF NOT EXISTS headline_sentiments (
    url TEXT NOT NULL,
    symbol TEXT NOT NULL,
    model TEXT NOT NULL,
    sentiment TEXT NOT NULL,
    PRIMARY KEY (url, symbol, model)
);
CREATE TABLE IF NOT EXISTS headline_vectors (
    url TEXT NOT NULL,
    symbol TEXT NOT NULL,
    model TEXT NOT NULL,
    vector BLOB NOT NULL,
    PRIMARY KEY (url, symbol, model)
);
CREATE TABLE IF NOT EXISTS stock_summaries (
    report_date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    model TEXT NOT NULL,
    summary TEXT NOT NULL,
    PRIMARY KEY (report_date, symbol, model)
);
"""


def open_database(path: Path) -> sqlite3.Connection:
    """Open the database file, creating it and its tables on first use."""
    path.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(path)
    database.executescript(SCHEMA)
    return database
