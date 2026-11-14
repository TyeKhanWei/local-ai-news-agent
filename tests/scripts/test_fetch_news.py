import runpy
from pathlib import Path

from ai_workspace.digest.fetch import SourceResult

from ai_workspace.core import config
from ai_workspace.digest import fetch

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "fetch_news.py")


def test_the_script_reports_each_source_and_the_totals(monkeypatch, tmp_path, capsys):
    results = [
        SourceResult("Up", found=20, new=3),
        SourceResult("Down", error="TimeoutError: timed out"),
    ]

    def fake_fetch_news(database):
        database.execute("SELECT 1")  # the script must hand over an open database
        return results

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(fetch, "fetch_news", fake_fetch_news)

    runpy.run_path(SCRIPT, run_name="__main__")

    output = capsys.readouterr().out
    assert "Up" in output
    assert "20 found" in output
    assert "3 new" in output
    assert "Down" in output
    assert "TimeoutError: timed out" in output
    assert "3 new articles saved" in output
    assert "1 of 2 sources failed" in output
