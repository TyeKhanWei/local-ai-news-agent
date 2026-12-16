"""Headlines for the watchlist: one news search feed per company, read like the digest's feeds."""

import sqlite3
import urllib.parse
from dataclasses import dataclass

from ai_workspace.core import config, feeds, web
from ai_workspace.core.storage.stocks import Headline, save_headlines


@dataclass(frozen=True)
class NewsResult:
    """What happened to one stock's news feed during one run."""

    symbol: str
    found: int = 0
    new: int = 0
    error: str = ""


def news_url(name: str) -> str:
    """Return the news search feed for a company name."""
    return config.STOCK_NEWS_URL.format(name=urllib.parse.quote_plus(name))


def fetch_stock_news(database: sqlite3.Connection) -> list[NewsResult]:
    """Read each stock's news feed once and save the headlines not seen before.

    A feed that fails is reported in its result, and the others still run.
    """
    results = []
    for symbol, name in config.WATCHLIST.items():
        try:
            articles = feeds.parse_feed(web.download(news_url(name)), name)
        except feeds.FEED_ERRORS as error:
            message = f"{type(error).__name__}: {error}"
            results.append(NewsResult(symbol, error=message))
            continue
        headlines = [
            Headline(symbol, article.url, article.title, article.published)
            for article in articles
            if article.title
        ]
        new = save_headlines(database, headlines)
        results.append(NewsResult(symbol, found=len(headlines), new=new))
    return results
