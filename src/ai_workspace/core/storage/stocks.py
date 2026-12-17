"""Saves and reads the stock helper's records: prices, headlines, their sentiment and summaries."""

import sqlite3
from dataclasses import dataclass

from ai_workspace.core.storage.chunks import vector_from_bytes, vector_to_bytes


@dataclass(frozen=True)
class Headline:
    """One news headline about a stock on the watchlist."""

    symbol: str
    url: str
    title: str
    published: str | None  # ISO 8601 in UTC, or None if the feed gave no date


def save_prices(
    database: sqlite3.Connection, symbol: str, closes: list[tuple[str, float]]
) -> None:
    """Save a stock's closing price for each day; a day saved before is updated."""
    with database:
        database.executemany(
            "INSERT OR REPLACE INTO prices (symbol, day, close) VALUES (?, ?, ?)",
            [(symbol, day, close) for day, close in closes],
        )


def load_prices(database: sqlite3.Connection, symbol: str) -> list[tuple[str, float]]:
    """Return a stock's saved closing prices, oldest day first."""
    rows = database.execute(
        "SELECT day, close FROM prices WHERE symbol = ? ORDER BY day", (symbol,)
    )
    return rows.fetchall()


def save_headlines(database: sqlite3.Connection, headlines: list[Headline]) -> int:
    """Save the headlines not seen before for their stock and return how many were new."""
    with database:
        before = database.total_changes
        database.executemany(
            "INSERT OR IGNORE INTO stock_news (url, symbol, title, published) VALUES (?, ?, ?, ?)",
            [(h.url, h.symbol, h.title, h.published) for h in headlines],
        )
        return database.total_changes - before


def headlines_since(
    database: sqlite3.Connection, symbol: str, since: str
) -> list[Headline]:
    """Return a stock's headlines published since a time (ISO 8601 in UTC), newest first."""
    rows = database.execute(
        """
        SELECT symbol, url, title, published FROM stock_news
        WHERE symbol = ? AND published >= ?
        ORDER BY published DESC
        """,
        (symbol, since),
    )
    return [Headline(*row) for row in rows]


def save_stock_summary(
    database: sqlite3.Connection,
    report_date: str,
    symbol: str,
    model: str,
    summary: str,
) -> None:
    """Save the model's news summary for one stock in one day's report."""
    with database:
        database.execute(
            "INSERT OR REPLACE INTO stock_summaries VALUES (?, ?, ?, ?)",
            (report_date, symbol, model, summary),
        )


def load_stock_summary(
    database: sqlite3.Connection, report_date: str, symbol: str, model: str
) -> str | None:
    """Return the saved news summary for one stock in one day's report, if there is one."""
    row = database.execute(
        "SELECT summary FROM stock_summaries WHERE report_date = ? AND symbol = ? AND model = ?",
        (report_date, symbol, model),
    ).fetchone()
    return row[0] if row else None


def headlines_without(
    database: sqlite3.Connection, table: str, model: str
) -> list[Headline]:
    """Return every headline that has no row from this model yet in a per-headline table."""
    if table not in ("headline_sentiments", "headline_vectors"):
        raise ValueError(f"not a per-headline table: {table}")
    rows = database.execute(
        f"""
        SELECT n.symbol, n.url, n.title, n.published FROM stock_news n
        WHERE NOT EXISTS (
            SELECT 1 FROM {table} t
            WHERE t.url = n.url AND t.symbol = n.symbol AND t.model = ?
        )
        ORDER BY n.published
        """,  # noqa: S608 - the table name is one of two fixed names, checked above
        (model,),
    )
    return [Headline(*row) for row in rows]


def save_sentiment(
    database: sqlite3.Connection, headline: Headline, model: str, sentiment: str
) -> None:
    """Save the sentiment a model gave one headline."""
    with database:
        database.execute(
            "INSERT OR REPLACE INTO headline_sentiments VALUES (?, ?, ?, ?)",
            (headline.url, headline.symbol, model, sentiment),
        )


def sentiments_by_model(
    database: sqlite3.Connection, model: str
) -> dict[tuple[str, str], str]:
    """Return every sentiment this model gave, by (web address, stock)."""
    rows = database.execute(
        "SELECT url, symbol, sentiment FROM headline_sentiments WHERE model = ?",
        (model,),
    )
    return {(url, symbol): sentiment for url, symbol, sentiment in rows}


def save_headline_vectors(
    database: sqlite3.Connection,
    model: str,
    pairs: list[tuple[Headline, list[float]]],
) -> None:
    """Save the embedding of each headline's title."""
    with database:
        database.executemany(
            "INSERT OR REPLACE INTO headline_vectors VALUES (?, ?, ?, ?)",
            [(h.url, h.symbol, model, vector_to_bytes(v)) for h, v in pairs],
        )


def headline_vectors(
    database: sqlite3.Connection, model: str
) -> dict[tuple[str, str], list[float]]:
    """Return every saved headline embedding from this model, by (web address, stock)."""
    rows = database.execute(
        "SELECT url, symbol, vector FROM headline_vectors WHERE model = ?", (model,)
    )
    return {(url, symbol): vector_from_bytes(data) for url, symbol, data in rows}


def stock_report_posted(database: sqlite3.Connection, report_date: str) -> int:
    """Return how many of the day's report messages Discord has accepted so far."""
    row = database.execute(
        "SELECT posted FROM sent_stock_reports WHERE report_date = ?", (report_date,)
    ).fetchone()
    return row[0] if row else 0


def save_stock_report_posted(
    database: sqlite3.Connection, report_date: str, posted: int
) -> None:
    """Record how many of the day's report messages are posted, right after each one."""
    with database:
        database.execute(
            "INSERT INTO sent_stock_reports (report_date, posted) VALUES (?, ?)"
            " ON CONFLICT (report_date) DO UPDATE SET posted = excluded.posted",
            (report_date, posted),
        )


def mark_stock_report_sent(database: sqlite3.Connection, report_date: str) -> None:
    """Record that every message of the day's report is posted."""
    with database:
        database.execute(
            "INSERT INTO sent_stock_reports (report_date, posted, sent) VALUES (?, 0, 1)"
            " ON CONFLICT (report_date) DO UPDATE SET sent = 1",
            (report_date,),
        )


def stock_report_was_sent(database: sqlite3.Connection, report_date: str) -> bool:
    """Say whether the day's report has been posted in full."""
    row = database.execute(
        "SELECT sent FROM sent_stock_reports WHERE report_date = ?", (report_date,)
    ).fetchone()
    return bool(row and row[0])
