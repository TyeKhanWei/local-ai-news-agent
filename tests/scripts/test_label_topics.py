import runpy
from datetime import UTC, datetime
from pathlib import Path

from ai_workspace.core import config, llm
from ai_workspace.core.storage.articles import Article
from ai_workspace.digest import topics

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "label_topics.py")


def test_the_script_prints_each_label_and_the_count(monkeypatch, tmp_path, capsys):
    article = Article("Example", "https://example.com/a", "A title", None, "text")

    def fake_label_topics(database, since):
        assert since < datetime.now(UTC).isoformat()  # a moment in the past
        database.execute("SELECT 1")  # the script must hand over an open database
        yield article, "research"

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(topics, "label_topics", fake_label_topics)
    unloaded = []
    monkeypatch.setattr(llm, "unload", unloaded.append)

    runpy.run_path(SCRIPT, run_name="__main__")

    output = capsys.readouterr().out
    assert "research    Example: A title" in output
    assert f"Topics labelled with {config.TOPIC_MODEL}: 1" in output
    assert unloaded == [config.TOPIC_MODEL]
