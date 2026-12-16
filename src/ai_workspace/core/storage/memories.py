"""Saves and reads the agent's memory: each past question and answer, with its meaning vector."""

import sqlite3
from dataclasses import dataclass

from ai_workspace.core.storage.chunks import vector_from_bytes, vector_to_bytes


@dataclass(frozen=True)
class Memory:
    """One past chat with the agent."""

    asked_at: str  # ISO 8601 in UTC
    question: str
    answer: str
    vector: list[float]


def save_memory(database: sqlite3.Connection, memory: Memory, model: str) -> None:
    """Save one chat, with the embedding model that made its vector."""
    with database:
        database.execute(
            "INSERT INTO agent_memories (asked_at, question, answer, model, vector)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                memory.asked_at,
                memory.question,
                memory.answer,
                model,
                vector_to_bytes(memory.vector),
            ),
        )


def load_memories(database: sqlite3.Connection, model: str) -> list[Memory]:
    """Return every saved chat whose vector this embedding model made, oldest first."""
    rows = database.execute(
        "SELECT asked_at, question, answer, vector FROM agent_memories"
        " WHERE model = ? ORDER BY id",
        (model,),
    )
    return [Memory(at, q, a, vector_from_bytes(v)) for at, q, a, v in rows]
