import runpy
from pathlib import Path

import pytest

from ai_workspace import assistant
from ai_workspace.chat import bot
from ai_workspace.core import config

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "chat_bot.py")


def test_kopi_starts_with_the_agents_answer(monkeypatch):
    started = []
    monkeypatch.setattr(config, "DISCORD_BOT_TOKEN", "a token")
    monkeypatch.setattr(bot, "run", started.append)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert started == [assistant.answer]


def test_kopi_does_not_start_without_a_token(monkeypatch):
    monkeypatch.setattr(config, "DISCORD_BOT_TOKEN", "")
    monkeypatch.setattr(bot, "run", lambda _: pytest.fail("started"))

    with pytest.raises(SystemExit, match="DISCORD_BOT_TOKEN"):
        runpy.run_path(SCRIPT, run_name="__main__")
