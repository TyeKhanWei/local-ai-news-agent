import runpy
from contextlib import closing
from pathlib import Path

from ai_workspace.core import config, llm
from ai_workspace.core.storage.articles import Article, save_new_articles, save_topic
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest import topics

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "label_with_teacher.py")


def test_the_teacher_labels_posts_and_its_agreement_is_reported(
    monkeypatch, tmp_path, capsys
):
    posts = [
        Article(
            "Example",
            f"https://example.com/{n}",
            f"Post {n}",
            "2026-11-20T08:00:00+00:00",
            "x",
        )
        for n in range(3)
    ]
    with closing(open_database(tmp_path / "news.db")) as database:
        save_new_articles(database, posts)
        for post in posts:
            save_topic(database, post.url, config.TOPIC_MODEL, "tools")
    used, unloaded = [], []

    def fake_chat(_prompt, model):
        used.append(model)
        return "tools" if len(used) < 3 else "research"  # the last one disagrees

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(
        config, "TOPIC_MODEL", config.TOPIC_MODEL
    )  # the script changes it
    monkeypatch.setattr(topics, "chat", fake_chat)
    monkeypatch.setattr(llm, "unload", unloaded.append)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert used == [config.TEACHER_MODEL] * 3
    assert unloaded == [config.TEACHER_MODEL]
    out = capsys.readouterr().out
    assert "Teacher labels (gemma4:12b): 3" in out
    assert "agrees with the teacher on 2 of 3 posts (67%)" in out
