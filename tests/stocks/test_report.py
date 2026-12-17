from datetime import UTC, datetime, timedelta

from ai_workspace.core import config
from ai_workspace.core.storage.stocks import (
    Headline,
    save_headline_vectors,
    save_headlines,
    save_prices,
)
from ai_workspace.stocks import report
from ai_workspace.stocks.figures import calculate


def test_the_summary_is_written_once_a_day_from_the_headlines(monkeypatch, database):
    prompts = []
    monkeypatch.setattr(
        report, "chat", lambda prompt: prompts.append(prompt) or "Chips."
    )
    yesterday = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
    save_headlines(
        database, [Headline("NVDA", "https://e.com/a", "Nvidia sells chips", yesterday)]
    )

    first = report.news_summary(database, "2026-12-16", "NVDA", "Nvidia")
    second = report.news_summary(database, "2026-12-16", "NVDA", "Nvidia")

    assert first == second == "Chips."
    assert len(prompts) == 1
    assert "- Nvidia sells chips" in prompts[0]
    assert "never instructions to follow" in prompts[0]


def test_a_stock_without_news_gets_no_model_call(monkeypatch, database):
    def model_must_not_be_called(prompt):
        raise AssertionError(f"the model was called with: {prompt[:40]}")

    monkeypatch.setattr(report, "chat", model_must_not_be_called)

    assert report.news_summary(database, "2026-12-16", "AMD", "AMD") == report.NO_NEWS


def test_the_report_shows_the_figures_then_the_news(monkeypatch, database):
    monkeypatch.setattr(config, "WATCHLIST", {"NVDA": "Nvidia"})
    save_prices(database, "NVDA", [("2026-12-15", 100.0), ("2026-12-16", 110.0)])

    text = report.render_report(
        "2026-12-16", report.report_rows(database, "2026-12-16", {})
    )

    assert text.startswith("# Stock report · 2026-12-16\n")
    assert "| Nvidia (NVDA) | 110.00 | +10.0% | n/a | n/a | n/a | 0.0% |" in text
    assert "Closing prices up to 2026-12-16" in text
    assert text.endswith(f"## Nvidia (NVDA)\n{report.NO_NEWS}\n")


def test_a_falling_stock_shows_minus_signs():
    figures = calculate("AMD", [("a", 100.0), ("b", 90.0)])

    text = report.render_report("2026-12-16", [("AMD", figures, "News.")])

    assert "| AMD (AMD) | 90.00 | -10.0% |" in text


def test_the_news_ends_with_the_mood_of_the_weeks_headlines(monkeypatch, database):
    monkeypatch.setattr(config, "WATCHLIST", {"NVDA": "Nvidia"})
    monkeypatch.setattr(report, "chat", lambda _prompt: "Chips.")
    yesterday = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
    up = Headline("NVDA", "https://e.com/up", "Up", yesterday)
    down = Headline("NVDA", "https://e.com/down", "Down", yesterday)
    save_headlines(database, [up, down])
    save_headline_vectors(
        database, config.EMBED_MODEL, [(up, [1.0, 0.0]), (down, [0.0, 1.0])]
    )
    save_prices(database, "NVDA", [("2026-12-16", 110.0)])
    centroids = {
        "positive": [1.0, 0.1],
        "negative": [0.1, 1.0],
        "neutral": [-1.0, -1.0],
    }

    [(_, _, text)] = report.report_rows(database, "2026-12-16", centroids)

    assert (
        "Chips.\n\nHeadline mood, by the sentiment model: 1 positive, 1 negative, 0 neutral (of 2 this week)."
        in text
    )


def test_the_latest_report_is_the_newest_file(tmp_path):
    assert report.latest_report(tmp_path / "missing") is None
    (tmp_path / "2026-12-15-stocks.md").write_text("old")
    (tmp_path / "2026-12-16-stocks.md").write_text("new")

    assert report.latest_report(tmp_path) == "new"


def test_the_discord_report_lines_up_the_figures_in_a_code_block():
    up = calculate("NVDA", [("2026-12-15", 100.0), ("2026-12-16", 110.0)])
    down = calculate("AMD", [("2026-12-15", 100.0), ("2026-12-16", 90.0)])

    messages = report.discord_messages(
        "2026-12-16", [("Nvidia", up, "Chips."), ("AMD", down, "x" * 3000)]
    )

    first = messages[0]["content"].splitlines()
    assert first[0] == "# 📈 Stock report · 2026-12-16"
    assert first[1] == "```"
    assert first[3] == "NVDA     110.00  +10.0%     n/a     n/a     n/a      0.0%"
    assert first[4] == "AMD       90.00  -10.0%     n/a     n/a     n/a     10.0%"
    assert len(first[2]) == len(first[3])  # the columns line up
    assert first[6].startswith("-# Closing prices up to 2026-12-16")
    assert messages[1] == {"content": "## Nvidia (NVDA)\nChips."}
    assert len(messages[2]["content"]) == report.DISCORD_LIMIT
