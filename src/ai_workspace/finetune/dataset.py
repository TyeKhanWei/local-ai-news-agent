"""Turns the teacher's labels into chat examples that a model can be fine-tuned on."""

import json
from pathlib import Path


def chat_example(prompt: str, topic: str) -> dict[str, list[dict[str, str]]]:
    """Return one example: the labelling prompt as the user's turn, the teacher's topic as the reply."""
    return {
        "messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": topic},
        ]
    }


def write_examples(path: Path, examples: list[dict[str, list[dict[str, str]]]]) -> None:
    """Write the examples as JSON Lines, the format the trainer reads: one object per line."""
    path.write_text(
        "".join(json.dumps(example, ensure_ascii=False) + "\n" for example in examples),
        encoding="utf-8",
    )
