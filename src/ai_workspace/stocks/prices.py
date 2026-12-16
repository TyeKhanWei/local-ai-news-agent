"""Daily closing prices: download them for the watchlist and read Yahoo Finance's chart data."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from ai_workspace.core import config, web
from ai_workspace.core.storage.stocks import save_prices

# Everything that can go wrong while reading one stock: the network, the server, the data.
PRICE_ERRORS = (*web.WEB_ERRORS, ValueError, KeyError, TypeError)


@dataclass(frozen=True)
class PriceResult:
    """What happened to one stock during one run."""

    symbol: str
    days: int = 0
    error: str = ""


def parse_chart(data: bytes) -> list[tuple[str, float]]:
    """Turn Yahoo Finance's chart JSON into (day, closing price) pairs, oldest first.

    The data is untrusted, so anything not shaped as expected stops with an error.
    Days without a closing price (a trading halt, or today before the close) are left out.
    """
    result = json.loads(data)["chart"]["result"][0]
    offset = timedelta(seconds=int(result["meta"]["gmtoffset"]))
    times = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]
    if len(times) != len(closes):
        raise ValueError("the chart has a different number of days and prices")
    pairs = []
    for moment, close in zip(times, closes, strict=True):
        if close is None:
            continue
        # The exchange's own date: a close at 16:00 in New York is still that day there.
        day = (datetime.fromtimestamp(int(moment), UTC) + offset).date().isoformat()
        pairs.append((day, round(float(close), 4)))
    return pairs


def fetch_prices(database: sqlite3.Connection) -> list[PriceResult]:
    """Download two years of closing prices for each stock on the watchlist and save them.

    A stock that fails is reported in its result, and the others still run.
    """
    results = []
    for symbol in config.WATCHLIST:
        try:
            closes = parse_chart(web.download(config.PRICE_URL.format(symbol=symbol)))
        except PRICE_ERRORS as error:
            results.append(
                PriceResult(symbol, error=f"{type(error).__name__}: {error}")
            )
            continue
        save_prices(database, symbol, closes)
        results.append(PriceResult(symbol, days=len(closes)))
    return results
