import builtins
import runpy
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.digest import rate

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "rate_stories.py")


def test_the_script_asks_at_the_keyboard_and_prints_the_totals(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")

    def fake_rate_cards(database, ask):
        database.execute("SELECT 1")  # it gets an open database
        assert ask is builtins.input
        return 0

    monkeypatch.setattr(rate, "rate_cards", fake_rate_cards)

    runpy.run_path(SCRIPT, run_name="__main__")

    out = capsys.readouterr().out
    assert "Rated now: 0." in out
    assert "Ratings saved in all: 0 👍 and 0 👎." in out


def test_ctrl_d_stops_without_an_error(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")

    def keyboard_closed(*_):
        raise EOFError

    monkeypatch.setattr(rate, "rate_cards", keyboard_closed)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert "Ratings saved in all" in capsys.readouterr().out
