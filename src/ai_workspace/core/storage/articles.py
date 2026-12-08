"""Saves and reads news articles and what the model wrote about each: summaries and topics."""

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Article:
    """One post from a news source, as it is stored."""

    source: str
    url: str
    title: str
    published: str | None  # ISO 8601 time in UTC, or None when the feed gives no date
    content: str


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


def articles_between(
    database: sqlite3.Connection, since: str, until: str
) -> list[Article]:
    """Return the articles published from one time up to another, newest first."""
    rows = database.execute(
        """
        SELECT source, url, title, published, content
        FROM articles
        WHERE published >= ? AND published <= ?
        ORDER BY published DESC
        """,
        (since, until),
    )
    return [Article(*row) for row in rows]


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
    # The columns are selected in the order of Article's fields.
    return [Article(*row) for row in rows]


def save_summary(
    database: sqlite3.Connection, url: str, model: str, summary: str
) -> None:
    """Save one model's summary of one article."""
    database.execute(
        "INSERT INTO summaries (url, model, summary) VALUES (?, ?, ?)",
        (url, model, summary),
    )
    database.commit()


def articles_without_topic(
    database: sqlite3.Connection, since: str, model: str
) -> list[Article]:
    """Return the articles published since the given time that this model has not given a topic."""
    rows = database.execute(
        """
        SELECT source, url, title, published, content
        FROM articles
        WHERE published >= ?
          AND url NOT IN (SELECT url FROM topics WHERE model = ?)
        ORDER BY published
        """,
        (since, model),
    )
    return [Article(*row) for row in rows]


def save_topic(database: sqlite3.Connection, url: str, model: str, topic: str) -> None:
    """Save the topic one model gave one article."""
    database.execute(
        "INSERT INTO topics (url, model, topic) VALUES (?, ?, ?)",
        (url, model, topic),
    )
    database.commit()


def topics_by_model(database: sqlite3.Connection, model: str) -> dict[str, str]:
    """Return every topic this model gave, by the article's web address."""
    rows = database.execute("SELECT url, topic FROM topics WHERE model = ?", (model,))
    return dict(rows.fetchall())
