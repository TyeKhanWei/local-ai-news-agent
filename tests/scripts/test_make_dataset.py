import json
import runpy
from contextlib import closing
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles, save_topic
from ai_workspace.core.storage.database import open_database
from ai_workspace.finetune import split

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "make_dataset.py")


def test_train_and_valid_posts_become_examples_and_test_posts_stay_out(
    monkeypatch, tmp_path, capsys
):
    parts = {
        "https://e.com/train": "train",
        "https://e.com/valid": "valid",
        "https://e.com/test": "test",
    }
    posts = [
        Article(
            "Example", url, f"About {part}", "2026-11-20T08:00:00+00:00", "<p>Text</p>"
        )
        for url, part in parts.items()
    ]
    with closing(open_database(tmp_path / "news.db")) as database:
        save_new_articles(database, posts)
        for post in posts:
            save_topic(database, post.url, config.TEACHER_MODEL, "models")
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "FINETUNE_DIR", tmp_path / "finetune")
    monkeypatch.setattr(split, "part_of", parts.__getitem__)

    runpy.run_path(SCRIPT, run_name="__main__")

    for part in ("train", "valid"):
        [line] = (
            (tmp_path / "finetune" / f"{part}.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        user, reply = json.loads(line)["messages"]
        assert f"Title: About {part}" in user["content"]
        assert reply == {"role": "assistant", "content": "models"}
    assert "train: 1 examples (models 1)" in capsys.readouterr().out
