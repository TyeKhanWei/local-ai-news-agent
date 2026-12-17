import runpy
from datetime import date
from pathlib import Path

import pytest

from ai_workspace.core import config, llm, webhook
from ai_workspace.digest import brief, compose, fetch, summarize, topics
from ai_workspace.rag import chunks
from ai_workspace.stocks import news, prices, report, sentiment
from ai_workspace.stocks.figures import calculate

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

    def fake_prices(_database):
        ran.append("prices")
        return []

    def fake_stock_news(_database):
        ran.append("stock news")
        return []

    def fake_rows(_database, _report_date, _centroids):
        ran.append("report")
        return [("Nvidia", calculate("NVDA", [("2026-12-16", 1.0)]), "News.")]

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(prices, "fetch_prices", fake_prices)
    monkeypatch.setattr(news, "fetch_stock_news", fake_stock_news)
    monkeypatch.setattr(sentiment, "embed_headlines", lambda _database: 0)
    monkeypatch.setattr(report, "report_rows", fake_rows)
    monkeypatch.setattr(fetch, "fetch_news", fake_fetch)
    monkeypatch.setattr(summarize, "summarize_news", fake_summarize)
    monkeypatch.setattr(topics, "label_topics", fake_label)
    monkeypatch.setattr(brief, "make_brief", fake_brief)
    monkeypatch.setattr(compose, "build_digest", fake_build)
    monkeypatch.setattr(webhook, "send_to_discord", fake_send)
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
            "prices",
            "stock news",
            f"unload {config.EMBED_MODEL}",
            "report",
            f"unload {config.MODEL}",
            "send 2",  # the figures, then Nvidia's news
        ]
    )


def test_a_failed_stock_report_is_tried_again_without_the_digest(steps, monkeypatch):
    monkeypatch.setattr(config, "DIGEST_EARLIEST_HOUR", 0)

    def stock_news_fails(_database):
        steps.append("stock news")
        raise TimeoutError("feed timed out")

    monkeypatch.setattr(news, "fetch_stock_news", stock_news_fails)
    with pytest.raises(TimeoutError):
        runpy.run_path(SCRIPT, run_name="__main__")
    steps.clear()
    monkeypatch.setattr(news, "fetch_stock_news", lambda _database: [])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert steps[0] == "prices"  # the digest was sent, so only the report runs
    assert steps[-1] == "send 2"


def test_nothing_runs_before_the_earliest_hour(steps, monkeypatch):
    monkeypatch.setattr(config, "DIGEST_EARLIEST_HOUR", 24)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert steps == []
