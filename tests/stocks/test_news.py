from ai_workspace.core import web
from ai_workspace.core.storage.stocks import headlines_since
from ai_workspace.stocks import news

FEED = b"""<rss version="2.0"><channel>
<item><title>Nvidia sells more chips - Example News</title><link>https://e.com/a</link>
<pubDate>Tue, 15 Dec 2026 08:00:00 +0000</pubDate></item>
<item><title></title><link>https://e.com/empty</link></item>
</channel></rss>"""


def test_the_feed_address_carries_the_company_name_safely():
    assert "%22Alphabet+Inc%22" in news.news_url("Alphabet Inc")


def test_headlines_are_saved_per_stock_and_a_failing_feed_is_reported(
    monkeypatch, database
):
    def fake_download(url):
        if "AMD" in url:
            raise TimeoutError("timed out")
        return FEED

    monkeypatch.setattr(news.config, "WATCHLIST", {"NVDA": "Nvidia", "AMD": "AMD"})
    monkeypatch.setattr(web, "download", fake_download)

    first = news.fetch_stock_news(database)
    second = news.fetch_stock_news(database)

    assert first == [
        news.NewsResult("NVDA", found=1, new=1),
        news.NewsResult("AMD", error="TimeoutError: timed out"),
    ]
    assert second[0] == news.NewsResult("NVDA", found=1, new=0)
    [saved] = headlines_since(database, "NVDA", "2026-12-01T00:00:00+00:00")
    assert saved.title == "Nvidia sells more chips - Example News"
