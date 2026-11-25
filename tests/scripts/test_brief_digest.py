import runpy
from datetime import date
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.digest import brief

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "brief_digest.py")


def test_the_script_prints_the_overview_and_the_top_stories(
    monkeypatch, tmp_path, capsys
):
    article = Article("Example", "https://example.com/a", "Big launch", None, "text")

    def fake_make_brief(database, digest_date):
        database.execute("SELECT 1")  # the script must hand over an open database
        assert digest_date == date.today().isoformat()
        return "Today a big model came out.", [(article, "A summary.")]

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(brief, "make_brief", fake_make_brief)

    runpy.run_path(SCRIPT, run_name="__main__")

    output = capsys.readouterr().out
    assert "Today a big model came out." in output
    assert "1. Example: Big launch" in output
