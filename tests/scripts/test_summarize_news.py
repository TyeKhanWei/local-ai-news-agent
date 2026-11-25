import runpy
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.digest import summarize

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "summarize_news.py")


def test_the_script_prints_each_summary_and_the_count(monkeypatch, tmp_path, capsys):
    article = Article("Example", "https://example.com/a", "A title", None, "text")

    def fake_summarize_news(database):
        database.execute("SELECT 1")  # the script must hand over an open database
        yield article, "A summary."

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(summarize, "summarize_news", fake_summarize_news)

    runpy.run_path(SCRIPT, run_name="__main__")

    output = capsys.readouterr().out
    assert "Example: A title" in output
    assert "A summary." in output
    assert f"Summaries written with {config.MODEL}: 1" in output
