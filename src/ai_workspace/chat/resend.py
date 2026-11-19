"""Send the day's digest again when asked: Kopi's first command."""

import json
import re
from pathlib import Path
from typing import Any

# Asking for "today's news" with one of these verbs means the whole digest, not one story.
ASKING_VERBS = {"send", "show", "give", "share", "post"}


def wants_digest(question: str) -> bool:
    """Say whether a message asks for the digest rather than about one story."""
    found = set(re.findall(r"[a-z]+", question.lower()))
    if "resend" in found or "digest" in found:
        return True
    return {"today", "news"} <= found and bool(found & ASKING_VERBS)


def latest_digest(folder: Path) -> list[dict[str, Any]] | None:
    """Return the messages of the newest saved digest, or None if there is none.

    Digest files are named by date, so the last name in order is the newest.
    """
    files = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if not files:
        return None
    return json.loads(files[-1].read_text(encoding="utf-8"))
