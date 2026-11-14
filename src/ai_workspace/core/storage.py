"""The only code in the project that opens the database."""

import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Article:
    """One post from a news source, as it is stored."""

    source: str
    url: str
    title: str
    published: str | None  # ISO 8601 time in UTC, or None when the feed gives no date
    content: str


def open_database(path: Path) -> sqlite3.Connection:
    """Open the database file, creating it and its tables on first use."""
    path.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(path)
    database.execute(
        """
        CREATE TABLE IF NOT EXISTS summaries (
            url TEXT NOT NULL REFERENCES articles (url),
            model TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (url, model)
        )
        """
    )
    database.execute(
        """
        CREATE TABLE IF NOT EXISTS articles (
            url TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            published TEXT,
            content TEXT NOT NULL,
            fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    return database


def save_new_articles(database: sqlite3.Connection, articles: list[Article]) -> int:
    """Save the articles not seen before and return how many were new.

    An article's web address is its identity: one already in the table is skipped.
    """
    before = database.total_changes
    database.executemany(
        "INSERT OR IGNORE INTO articles (source, url, title, published, content)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (
                article.source,
                article.url,
                article.title,
                article.published,
                article.content,
            )
            for article in articles
        ],
    )
    database.commit()
    return database.total_changes - before


def articles_without_summary(
    database: sqlite3.Connection, since: str, model: str
) -> list[Article]:
    """Return the articles published since the given time that this model has not summarized.

    The time is ISO 8601 in UTC, the same form the published column uses.
    """
    rows = database.execute(
        """
        SELECT source, url, title, published, content
        FROM articles
        WHERE published >= ?
          AND url NOT IN (SELECT url FROM summaries WHERE model = ?)
        ORDER BY published
        """,
        (since, model),
    )
    return [
        Article(*row) for row in rows
    ]  # the columns above are in Article's field order


def save_summary(
    database: sqlite3.Connection, url: str, model: str, summary: str
) -> None:
    """Save one model's summary of one article."""
    database.execute(
        "INSERT INTO summaries (url, model, summary) VALUES (?, ?, ?)",
        (url, model, summary),
    )
    database.commit()
