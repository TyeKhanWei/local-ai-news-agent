import json
import runpy
import sys
from contextlib import closing
from pathlib import Path

import pytest

from ai_workspace.core import config, llm
from ai_workspace.core.storage.articles import Article, save_new_articles, save_topic
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest import topics
from ai_workspace.finetune import agreement

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "score_student.py")


@pytest.mark.parametrize(
    ("argv", "model"), [([], "qwen3.5-0.8b-topics3"), (["other:1b"], "other:1b")]
)
def test_the_student_is_scored_on_test_posts_only_and_the_result_saved(
    monkeypatch, tmp_path, capsys, argv, model
):
    posts = [
        Article(
            "Example",
            f"https://example.com/{n}",
            f"Post {n}",
            f"2026-11-2{n}T08:00:00+00:00",
            "x",
        )
        for n in range(4)
    ]
    with closing(open_database(tmp_path / "news.db")) as database:
        save_new_articles(database, posts)
        for post, topic in zip(
            posts, ["business", "business", "tools", "models"], strict=True
        ):
            save_topic(database, post.url, config.TEACHER_MODEL, topic)
    replies = iter(["business", "tools", "tools", "business"])
    used, unloaded = [], []

    def fake_chat(_prompt, model):
        used.append(model)
        return next(replies)

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(
        config, "TOPIC_MODEL", config.TOPIC_MODEL
    )  # the script changes it
    monkeypatch.setattr(agreement, "is_test_post", lambda url: not url.endswith("/3"))
    monkeypatch.setattr(topics, "chat", fake_chat)
    monkeypatch.setattr(llm, "unload", unloaded.append)
    monkeypatch.setattr(sys, "argv", ["score_student.py", *argv])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert used == [model] * 4  # every post is labelled; only 3 are test posts
    assert unloaded == [model]
    out = capsys.readouterr().out
    assert "Agrees with the teacher on 2 of 3 test posts (67%)." in out
    assert "Always saying business would get 2 of 3 (67%)." in out
    [saved] = (tmp_path / "results").glob(f"*-topics-{model.replace(':', '-')}.json")
    result = json.loads(saved.read_text(encoding="utf-8"))
    assert result["agrees"] == "2/3"
    assert result["by_topic"] == {"business": "1/2", "tools": "1/1"}


def test_more_than_one_model_stops_with_the_usage(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["score_student.py", "a", "b"])

    with pytest.raises(SystemExit, match="Usage"):
        runpy.run_path(SCRIPT, run_name="__main__")
