import pytest

from ai_workspace.stocks.figures import calculate, percent_change


def days(closes):
    return [(f"day {n:03}", close) for n, close in enumerate(closes)]


def test_percent_change_is_rounded_to_one_decimal():
    assert percent_change(200, 210) == 5.0
    assert percent_change(3, 2) == -33.3


def test_the_changes_compare_the_last_close_with_earlier_trading_days():
    closes = days([100.0] * 230 + [80.0] * 16 + [90.0, 95.0, 92.0, 98.0, 100.0, 110.0])

    figures = calculate("NVDA", closes)

    assert (figures.day, figures.close) == ("day 251", 110.0)
    assert figures.change_day == 10.0  # from 100
    assert figures.change_week == 22.2  # from 90, five trading days back
    assert figures.change_month == 37.5  # from 80, 21 trading days back
    assert figures.change_year is None  # 252 closes are one short of a year of changes
    assert (figures.year_high, figures.year_low) == (110.0, 80.0)
    assert figures.below_high == 0.0


def test_a_close_under_the_high_shows_how_far_below():
    figures = calculate("AMD", days([100.0, 200.0, 150.0]))

    assert figures.below_high == 25.0
    assert figures.change_week is None


def test_no_prices_stops_with_a_clear_error():
    with pytest.raises(ValueError, match="no prices saved for TSM"):
        calculate("TSM", [])
