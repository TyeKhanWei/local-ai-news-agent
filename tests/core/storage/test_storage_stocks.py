from ai_workspace.core.storage.stocks import (
    Headline,
    headlines_since,
    load_prices,
    load_stock_summary,
    save_headlines,
    save_prices,
    save_stock_summary,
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
