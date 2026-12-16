import runpy
from datetime import date
from pathlib import Path

import pytest

from ai_workspace.core import config, llm
from ai_workspace.digest import brief, compose, deliver, fetch, summarize, topics
from ai_workspace.rag import chunks

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "run_daily.py")


@pytest.fixture
def steps(monkeypatch, tmp_path):
    """Replace the steps with fakes that record the order they ran in."""
    ran = []

    def fake_fetch(database):
        database.execute("SELECT 1")
        ran.append("fetch")
        return []

    def fake_summarize(database):
        database.execute("SELECT 1")
        ran.append("summarize")
        return iter(())

    def fake_label(database, _since):
        database.execute("SELECT 1")
        ran.append("label")
        return iter(())

    def fake_brief(database, digest_date):
        database.execute("SELECT 1")
        assert digest_date == date.today().isoformat()
        ran.append("brief")
        return "", []

    def fake_build(database, digest_date):
        database.execute("SELECT 1")
        ran.append("build")
        return [{"content": f"# AI news · {digest_date}"}]

    def fake_send(messages):
        ran.append(f"send {len(messages)}")
        return list(range(len(messages)))

    def fake_index(database):
        database.execute("SELECT 1")
        ran.append("index")
        return iter(())

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")
    monkeypatch.setattr(fetch, "fetch_news", fake_fetch)
    monkeypatch.setattr(summarize, "summarize_news", fake_summarize)
    monkeypatch.setattr(topics, "label_topics", fake_label)
    monkeypatch.setattr(brief, "make_brief", fake_brief)
    monkeypatch.setattr(compose, "build_digest", fake_build)
    monkeypatch.setattr(deliver, "send_to_discord", fake_send)
    monkeypatch.setattr(chunks, "index_articles", fake_index)
    monkeypatch.setattr(
        llm, "unload", lambda model=None: ran.append(f"unload {model or config.MODEL}")
    )
    return ran


def test_the_steps_run_in_order_and_only_once_a_day(steps, monkeypatch):
    monkeypatch.setattr(config, "DIGEST_EARLIEST_HOUR", 0)

    runpy.run_path(SCRIPT, run_name="__main__")
    runpy.run_path(SCRIPT, run_name="__main__")

    assert (
        steps
        == [
            "fetch",
            "label",
            f"unload {config.TOPIC_MODEL}",  # before the chat model loads: one model at a time
            "summarize",
            "brief",
            "build",
            "send 1",
            f"unload {config.MODEL}",
            "index",
        ]
    )


def test_nothing_runs_before_the_earliest_hour(steps, monkeypatch):
    monkeypatch.setattr(config, "DIGEST_EARLIEST_HOUR", 24)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert steps == []
