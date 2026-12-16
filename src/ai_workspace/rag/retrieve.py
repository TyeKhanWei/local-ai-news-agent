"""Find the chunks of saved news closest in meaning to a question, in plain Python."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from ai_workspace.core import config
from ai_workspace.core.llm import embed
from ai_workspace.core.storage.chunks import Chunk, load_chunks
from ai_workspace.core.vectors import cosine
from ai_workspace.rag.chunks import as_query


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float  # cosine similarity with the question: 1.0 means the same meaning


def search(
    question: str, database: sqlite3.Connection, until: datetime, top: int
) -> list[Hit]:
    """Return the `top` chunks published up to `until` that are closest to the question, best first."""
    chunks = load_chunks(
        database, config.EMBED_MODEL, until.isoformat(timespec="seconds")
    )
    if not chunks:
        return []
    [wanted] = embed([as_query(question)])
    hits = [Hit(chunk, cosine(wanted, chunk.vector)) for chunk in chunks]
    return sorted(hits, key=lambda hit: hit.score, reverse=True)[:top]
