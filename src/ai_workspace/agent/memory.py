"""The agent's memory of past chats: save each one, and find the ones closest in meaning."""

import sqlite3
from datetime import UTC, datetime

from ai_workspace.core import config
from ai_workspace.core.llm import embed
from ai_workspace.core.storage.memories import Memory, load_memories, save_memory
from ai_workspace.core.vectors import cosine


def remember(database: sqlite3.Connection, question: str, answer: str) -> None:
    """Save a chat with the meaning vector of its question and answer together."""
    [vector] = embed([f"{question}\n{answer}"])
    asked_at = datetime.now(UTC).isoformat(timespec="seconds")
    save_memory(
        database, Memory(asked_at, question, answer, vector), config.EMBED_MODEL
    )


def recall(database: sqlite3.Connection, question: str) -> list[str]:
    """Return the past chats closest in meaning to a question, as short lines, closest first."""
    memories = load_memories(database, config.EMBED_MODEL)
    if not memories:
        return []
    [wanted] = embed([question])
    closest = sorted(memories, key=lambda m: cosine(wanted, m.vector), reverse=True)
    return [
        f"On {m.asked_at[:10]} you were asked {m.question!r} and answered {m.answer!r}"
        for m in closest[: config.AGENT_MEMORIES]
    ]
