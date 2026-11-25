"""Saves and reads the pieces of articles that search by meaning compares (Phase 3)."""

import sqlite3
from array import array
from dataclasses import dataclass

from ai_workspace.core.storage.articles import Article


@dataclass(frozen=True)
class Chunk:
    """One piece of an article, with the numbers that capture its meaning."""

    article: Article
    number: int  # its place in the article, from 0
    text: str
    vector: list[float]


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
