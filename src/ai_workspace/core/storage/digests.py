"""Saves and reads each day's digest: its posts, brief, delivery, Discord cards and ratings."""

import sqlite3

from ai_workspace.core.storage.articles import Article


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


def posted_count(database: sqlite3.Connection, digest_date: str) -> int:
    """Return how many messages of one day's digest Discord has accepted so far."""
    (count,) = database.execute(
        "SELECT COUNT(*) FROM posted_messages WHERE digest_date = ?", (digest_date,)
    ).fetchone()
    return count


def save_posted_message(
    database: sqlite3.Connection, digest_date: str, position: int, message_id: int
) -> None:
    """Record that Discord accepted one message of a day's digest, so a retry skips it."""
    database.execute(
        "INSERT INTO posted_messages (digest_date, position, message_id) VALUES (?, ?, ?)",
        (digest_date, position, message_id),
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


def save_rating(database: sqlite3.Connection, url: str, useful: bool) -> None:
    """Rate one article as useful or not. One rating is kept per article: a new one replaces the old."""
    database.execute(
        """
        INSERT INTO ratings (url, useful) VALUES (?, ?)
        ON CONFLICT (url) DO UPDATE
            SET useful = excluded.useful, rated_at = datetime('now')
        """,
        (url, int(useful)),
    )
    database.commit()


def rate_digest_message(
    database: sqlite3.Connection, message_id: int, useful: bool
) -> bool:
    """Rate the article behind a card message and say whether the message was a saved card."""
    row = database.execute(
        "SELECT url FROM digest_messages WHERE message_id = ?", (message_id,)
    ).fetchone()
    if row is None:
        return False
    save_rating(database, row[0], useful)
    return True


def unrated_cards(
    database: sqlite3.Connection, model: str
) -> list[tuple[Article, str | None]]:
    """Return the articles sent as top-story cards that have no rating yet, newest first.

    Each comes with this model's summary if it has one, to help decide.
    """
    rows = database.execute(
        """
        SELECT DISTINCT a.source, a.url, a.title, a.published, a.content, s.summary
        FROM digest_messages m
        JOIN articles a ON a.url = m.url
        LEFT JOIN summaries s ON s.url = a.url AND s.model = ?
        WHERE a.url NOT IN (SELECT url FROM ratings)
        ORDER BY a.published DESC
        """,
        (model,),
    )
    return [(Article(*row[:5]), row[5]) for row in rows]


def rating_counts(database: sqlite3.Connection) -> tuple[int, int]:
    """Return how many articles are rated useful and how many not useful."""
    useful, not_useful = database.execute(
        "SELECT COALESCE(SUM(useful), 0), COUNT(*) - COALESCE(SUM(useful), 0) FROM ratings"
    ).fetchone()
    return useful, not_useful
