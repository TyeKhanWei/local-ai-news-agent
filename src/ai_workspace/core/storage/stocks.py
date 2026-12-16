"""Saves and reads the stock helper's records: daily prices, headlines and news summaries."""

import sqlite3
from dataclasses import dataclass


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
