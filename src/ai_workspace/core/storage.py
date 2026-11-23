"""The only code in the project that opens the database."""

import sqlite3
from array import array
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


@dataclass(frozen=True)
class Chunk:
    """One piece of an article, with the numbers that capture its meaning."""

    article: Article
    number: int  # its place in the article, from 0
    text: str
    vector: list[float]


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
CREATE TABLE IF NOT EXISTS digest_messages (
    message_id INTEGER PRIMARY KEY,
    url TEXT NOT NULL REFERENCES articles (url)
);
CREATE TABLE IF NOT EXISTS ratings (
    url TEXT PRIMARY KEY REFERENCES articles (url),
    useful INTEGER NOT NULL,
    rated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def open_database(path: Path) -> sqlite3.Connection:
    """Open the database file, creating it and its tables on first use."""
    path.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(path)
    database.executescript(SCHEMA)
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


def vector_to_bytes(vector: list[float]) -> bytes:
    """Pack a vector as 4-byte floats: 768 numbers take 3 KB."""
    return array("f", vector).tobytes()


def vector_from_bytes(data: bytes) -> list[float]:
    """Unpack a vector packed by vector_to_bytes."""
    return array("f", data).tolist()


def articles_without_chunks(database: sqlite3.Connection, model: str) -> list[Article]:
    """Return every article this embedding model has not cut into chunks yet, oldest first."""
    rows = database.execute(
        """
        SELECT source, url, title, published, content
        FROM articles
        WHERE url NOT IN (SELECT url FROM chunks WHERE model = ?)
        ORDER BY published
        """,
        (model,),
    )
    return [Article(*row) for row in rows]


def save_chunks(
    database: sqlite3.Connection,
    url: str,
    model: str,
    chunks: list[tuple[str, list[float]]],
) -> None:
    """Save one article's chunks, in order, each with its vector, as one change."""
    with database:
        database.executemany(
            "INSERT INTO chunks (url, model, number, text, vector) VALUES (?, ?, ?, ?, ?)",
            [
                (url, model, number, text, vector_to_bytes(vector))
                for number, (text, vector) in enumerate(chunks)
            ],
        )


def load_chunks(database: sqlite3.Connection, model: str, until: str) -> list[Chunk]:
    """Return every chunk this embedding model made from articles published up to a time.

    An article without a date is included: its time is unknown, not late.
    """
    rows = database.execute(
        """
        SELECT a.source, a.url, a.title, a.published, a.content, c.number, c.text, c.vector
        FROM chunks c
        JOIN articles a ON a.url = c.url
        WHERE c.model = ? AND (a.published <= ? OR a.published IS NULL)
        ORDER BY a.published, a.url, c.number
        """,
        (model, until),
    )
    return [
        Chunk(Article(*row[:5]), row[5], row[6], vector_from_bytes(row[7]))
        for row in rows
    ]


def claim_posts_for_digest(
    database: sqlite3.Connection, digest_date: str, since: str, model: str
) -> list[tuple[Article, str | None]]:
    """Return the posts of one day's digest, newest first, each with this model's summary if it has one.

    A post published since the given time that is in no digest yet joins this one.
    A post stays in the digest it joined, so asking again for the same date gives the same posts.
    """
    database.execute(
        """
        INSERT INTO digest_items (url, digest_date)
        SELECT url, ? FROM articles
        WHERE published >= ? AND url NOT IN (SELECT url FROM digest_items)
        """,
        (digest_date, since),
    )
    database.commit()
    rows = database.execute(
        """
        SELECT a.source, a.url, a.title, a.published, a.content, s.summary
        FROM digest_items d
        JOIN articles a ON a.url = d.url
        LEFT JOIN summaries s ON s.url = a.url AND s.model = ?
        WHERE d.digest_date = ?
        ORDER BY a.published DESC
        """,
        (model, digest_date),
    )
    return [(Article(*row[:5]), row[5]) for row in rows]


def topics_for_digest(
    database: sqlite3.Connection, digest_date: str, model: str
) -> dict[str, str]:
    """Return the topic this model gave each post in one day's digest, by web address."""
    rows = database.execute(
        """
        SELECT t.url, t.topic
        FROM digest_items d
        JOIN topics t ON t.url = d.url AND t.model = ?
        WHERE d.digest_date = ?
        """,
        (model, digest_date),
    )
    return dict(rows.fetchall())


def save_brief(
    database: sqlite3.Connection,
    digest_date: str,
    model: str,
    overview: str,
    top_urls: list[str],
) -> None:
    """Save one day's overview and top stories, most important first, as one change."""
    with database:
        database.execute(
            "INSERT INTO overviews (digest_date, model, overview) VALUES (?, ?, ?)",
            (digest_date, model, overview),
        )
        database.executemany(
            "INSERT INTO top_stories (digest_date, model, rank, url) VALUES (?, ?, ?, ?)",
            [(digest_date, model, rank, url) for rank, url in enumerate(top_urls, 1)],
        )


def load_brief(
    database: sqlite3.Connection, digest_date: str, model: str
) -> tuple[str, list[str]] | None:
    """Return one day's saved overview and top story addresses, or None if there is none yet."""
    row = database.execute(
        "SELECT overview FROM overviews WHERE digest_date = ? AND model = ?",
        (digest_date, model),
    ).fetchone()
    if row is None:
        return None
    rows = database.execute(
        "SELECT url FROM top_stories WHERE digest_date = ? AND model = ? ORDER BY rank",
        (digest_date, model),
    )
    return row[0], [url for (url,) in rows]


def digest_was_sent(database: sqlite3.Connection, digest_date: str) -> bool:
    """Say whether the digest of the given day has already been delivered."""
    row = database.execute(
        "SELECT 1 FROM sent_digests WHERE digest_date = ?", (digest_date,)
    ).fetchone()
    return row is not None


def mark_digest_sent(database: sqlite3.Connection, digest_date: str) -> None:
    """Record that the digest of the given day has been delivered."""
    database.execute(
        "INSERT INTO sent_digests (digest_date) VALUES (?)", (digest_date,)
    )
    database.commit()


def save_digest_message(
    database: sqlite3.Connection, message_id: int, url: str
) -> None:
    """Remember that a message in Discord is the card of one article, so a reaction to it can rate it."""
    database.execute(
        "INSERT OR REPLACE INTO digest_messages (message_id, url) VALUES (?, ?)",
        (message_id, url),
    )
    database.commit()


def rate_digest_message(
    database: sqlite3.Connection, message_id: int, useful: bool
) -> bool:
    """Rate the article behind a card message and say whether the message was a saved card.

    One rating is kept per article: a new one replaces the old.
    """
    rated = database.execute(
        """
        INSERT INTO ratings (url, useful)
        SELECT url, ? FROM digest_messages WHERE message_id = ?
        ON CONFLICT (url) DO UPDATE
            SET useful = excluded.useful, rated_at = datetime('now')
        """,
        (int(useful), message_id),
    ).rowcount
    database.commit()
    return rated > 0
