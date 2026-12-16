"""The fetch step of the digest: read every source and save the posts not seen before."""

import sqlite3
from dataclasses import dataclass

from ai_workspace.core import feeds, web
from ai_workspace.core.storage.articles import save_new_articles
from ai_workspace.digest import sources


@dataclass(frozen=True)
class SourceResult:
    """What happened to one source during one run."""

    name: str
    found: int = 0
    new: int = 0
    error: str = ""


def fetch_news(database: sqlite3.Connection) -> list[SourceResult]:
    """Read every source once and save its new posts.

    A source that fails is reported in its result, and the others still run.
    """
    results = []
    for source in sources.load_sources():
        try:
            articles = feeds.parse_feed(web.download(source["url"]), source["name"])
        except feeds.FEED_ERRORS as error:
            message = f"{type(error).__name__}: {error}"
            results.append(SourceResult(source["name"], error=message))
            continue
        new = save_new_articles(database, articles)
        results.append(SourceResult(source["name"], found=len(articles), new=new))
    return results
