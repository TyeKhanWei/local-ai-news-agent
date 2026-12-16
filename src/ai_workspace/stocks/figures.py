"""The figures of the report, calculated by code from daily closing prices."""

from dataclasses import dataclass

# Trading days, not calendar days: about 5 in a week, 21 in a month and 252 in a year.
WEEK, MONTH, YEAR = 5, 21, 252


@dataclass(frozen=True)
class Figures:
    """One stock's latest close and how it moved. Changes are percentages, or None if too short."""

    symbol: str
    day: str
    close: float
    change_day: float | None
    change_week: float | None
    change_month: float | None
    change_year: float | None
    year_high: float
    year_low: float
    below_high: float  # how far the close is under the year's high, in percent


def percent_change(old: float, new: float) -> float:
    """Return the change from old to new in percent, rounded to one decimal."""
    return round((new - old) / old * 100, 1)


def calculate(symbol: str, closes: list[tuple[str, float]]) -> Figures:
    """Return the figures for one stock from its closing prices, oldest first."""
    if not closes:
        raise ValueError(f"no prices saved for {symbol}")
    year = [close for _, close in closes[-(YEAR + 1) :]]
    day, close = closes[-1]

    def change_over(days: int) -> float | None:
        return percent_change(year[-days - 1], close) if len(year) > days else None

    high = max(year)
    return Figures(
        symbol=symbol,
        day=day,
        close=close,
        change_day=change_over(1),
        change_week=change_over(WEEK),
        change_month=change_over(MONTH),
        change_year=change_over(YEAR),
        year_high=high,
        year_low=min(year),
        below_high=round((high - close) / high * 100, 1),
    )
