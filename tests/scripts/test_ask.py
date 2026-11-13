import runpy
from pathlib import Path

import pytest

from ai_workspace.core import llm

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "ask.py")


def test_ask_prints_the_models_reply(monkeypatch, capsys):
    """The words after the script name become one question for the model."""
    monkeypatch.setattr(llm, "chat", lambda prompt: f"reply to: {prompt}")
    monkeypatch.setattr("sys.argv", [SCRIPT, "Why", "is", "the", "sky", "blue?"])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert capsys.readouterr().out == "reply to: Why is the sky blue?\n"


def test_ask_without_a_question_shows_how_to_use_it(monkeypatch):
    monkeypatch.setattr("sys.argv", [SCRIPT])

    with pytest.raises(SystemExit) as stop:
        runpy.run_path(SCRIPT, run_name="__main__")

    assert "Usage" in str(stop.value)
