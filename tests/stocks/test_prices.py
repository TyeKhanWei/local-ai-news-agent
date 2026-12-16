import json

import pytest

from ai_workspace.core import web
from ai_workspace.core.storage.stocks import load_prices
from ai_workspace.stocks import prices

# The first time is 02:00 UTC on 15 Dec 2026, which is still 14 Dec in New York (UTC-5).
CHART = {
    "chart": {
        "result": [
            {
                "meta": {"gmtoffset": -18000},
                "timestamp": [1797300000, 1797368400, 1797454800],
                "indicators": {"quote": [{"close": [120.123456, None, 119.22]}]},
            }
        ]
    }
}


def test_the_chart_becomes_closing_prices_by_the_exchange_date():
    assert prices.parse_chart(json.dumps(CHART).encode()) == [
        ("2026-12-14", 120.1235),
        ("2026-12-16", 119.22),
    ]


def test_a_chart_with_missing_parts_stops_with_an_error():
    with pytest.raises(KeyError):
        prices.parse_chart(b'{"chart": {"result": [{"meta": {}}]}}')


def test_a_failing_stock_is_reported_and_the_rest_are_saved(monkeypatch, database):
    def fake_download(url):
        if "AMD" in url:
            raise TimeoutError("timed out")
        return json.dumps(CHART).encode()

    monkeypatch.setattr(prices.config, "WATCHLIST", {"NVDA": "Nvidia", "AMD": "AMD"})
    monkeypatch.setattr(web, "download", fake_download)

    results = prices.fetch_prices(database)

    assert results == [
        prices.PriceResult("NVDA", days=2),
        prices.PriceResult("AMD", error="TimeoutError: timed out"),
    ]
    assert len(load_prices(database, "NVDA")) == 2
