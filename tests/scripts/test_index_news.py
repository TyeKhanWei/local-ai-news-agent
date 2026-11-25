import runpy
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.rag import chunks

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "index_news.py")


def test_the_script_indexes_and_reports_the_counts(monkeypatch, tmp_path, capsys):
    article = Article("Example", "https://example.com/a", "A title", None, "text")

    def fake_index_articles(database):
        database.execute("SELECT 1")  # the script must hand over an open database
        yield article, 3
        yield article, 2

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(chunks, "index_articles", fake_index_articles)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert (
        f"Indexed 2 articles as 5 chunks with {config.EMBED_MODEL}"
        in capsys.readouterr().out
    )
