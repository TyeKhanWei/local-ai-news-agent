"""The agent's notes: the one place it may write, a single folder of text files."""

import re
from pathlib import Path

from ai_workspace.core import config


def note_path(folder: Path, title: str) -> Path:
    """Return the file for a note's title, always directly inside the notes folder.

    The title comes from the model, so it is untrusted: it is cut down to letters,
    digits and dashes, which leaves no way to name a file in another folder.
    """
    name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    if not name:
        raise ValueError("a note needs a title with letters or digits")
    path = (folder / f"{name}.md").resolve()
    if path.parent != folder.resolve():
        raise ValueError(f"a note must stay in {folder}")
    return path


def save_note(title: str, text: str) -> str:
    """Write a note to the notes folder, replacing one of the same title, and say where."""
    folder = config.AGENT_NOTES_DIR
    folder.mkdir(parents=True, exist_ok=True)
    try:
        path = note_path(folder, title)
    except ValueError as error:
        return f"Error: {error}."
    path.write_text(text.strip() + "\n", encoding="utf-8")
    return f"Saved the note as {path.name}."
