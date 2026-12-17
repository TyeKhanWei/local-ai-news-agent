import pytest

from ai_workspace.core.storage.stocks import (
    Headline,
    headline_vectors,
    headlines_since,
    headlines_without,
    load_prices,
    load_stock_summary,
    save_headline_vectors,
    save_headlines,
    save_prices,
    save_sentiment,
    save_stock_summary,
    sentiments_by_model,
)


def test_prices_come_back_oldest_first_and_a_day_saved_again_is_updated(database):
    save_prices(database, "NVDA", [("2026-12-15", 120.0), ("2026-12-14", 118.0)])
    save_prices(database, "NVDA", [("2026-12-15", 121.5)])
    save_prices(database, "AMD", [("2026-12-15", 90.0)])

    assert load_prices(database, "NVDA") == [
        ("2026-12-14", 118.0),
        ("2026-12-15", 121.5),
    ]


def test_a_headline_is_saved_once_and_read_back_newest_first(database):
    old = Headline("NVDA", "https://e.com/1", "Old news", "2026-12-01T08:00:00+00:00")
    new = Headline("NVDA", "https://e.com/2", "New news", "2026-12-15T08:00:00+00:00")

    assert save_headlines(database, [old, new]) == 2
    assert save_headlines(database, [new]) == 0
    assert headlines_since(database, "NVDA", "2026-12-10T00:00:00+00:00") == [new]
    assert headlines_since(database, "AMD", "2026-12-01T00:00:00+00:00") == []


def test_a_summary_is_kept_per_day_stock_and_model(database):
    save_stock_summary(database, "2026-12-16", "NVDA", "qwen", "Chips sold well.")

    assert (
        load_stock_summary(database, "2026-12-16", "NVDA", "qwen") == "Chips sold well."
    )
    assert load_stock_summary(database, "2026-12-16", "NVDA", "gemma") is None


def test_sentiments_and_vectors_are_kept_per_model_and_missing_ones_are_found(database):
    first = Headline("NVDA", "https://e.com/1", "Up", "2026-12-14T08:00:00+00:00")
    second = Headline("NVDA", "https://e.com/2", "Down", "2026-12-15T08:00:00+00:00")
    save_headlines(database, [first, second])
    save_sentiment(database, first, "gemma", "positive")
    save_headline_vectors(database, "embed", [(second, [0.5, 0.25])])

    assert headlines_without(database, "headline_sentiments", "gemma") == [second]
    assert headlines_without(database, "headline_vectors", "embed") == [first]
    assert sentiments_by_model(database, "gemma") == {(first.url, "NVDA"): "positive"}
    assert headline_vectors(database, "embed") == {(second.url, "NVDA"): [0.5, 0.25]}


def test_only_the_two_headline_tables_can_be_asked_for(database):
    with pytest.raises(ValueError, match="not a per-headline table"):
        headlines_without(database, "articles; DROP TABLE prices", "gemma")


def test_a_report_is_sent_only_once_every_message_is_posted(database):
    from ai_workspace.core.storage.stocks import (
        mark_stock_report_sent,
        save_stock_report_posted,
        stock_report_posted,
        stock_report_was_sent,
    )

    assert stock_report_posted(database, "2026-12-17") == 0
    save_stock_report_posted(database, "2026-12-17", 1)
    save_stock_report_posted(database, "2026-12-17", 2)

    assert stock_report_posted(database, "2026-12-17") == 2
    assert not stock_report_was_sent(database, "2026-12-17")
    mark_stock_report_sent(database, "2026-12-17")
    assert stock_report_was_sent(database, "2026-12-17")
    assert not stock_report_was_sent(database, "2026-12-18")
