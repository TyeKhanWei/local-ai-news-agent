"""The compose step of the digest: turn the day's posts and summaries into one readable file."""

import sqlite3
from datetime import UTC, datetime, timedelta

from ai_workspace.core import config
from ai_workspace.core.storage import Article, claim_posts_for_digest
from ai_workspace.digest import feeds
from ai_workspace.digest.summarize import plain_text

INTRODUCTION = (
    "Posts: {posts}. Sources: {sources}.\n\n"
    "The text under a title is the summary written by the local model ({model}) when the post "
    "was long enough, and the publisher's own teaser otherwise. A summary can get details wrong, "
    "so open the link before relying on it."
)


def build_digest(database: sqlite3.Connection, digest_date: str) -> str:
    """Return the digest for one day as Markdown, and record which posts went into it."""
    since = datetime.now(UTC) - timedelta(days=config.RECENT_DAYS)
    posts = claim_posts_for_digest(
        database, digest_date, since.isoformat(timespec="seconds"), config.MODEL
    )
    order = [source["name"] for source in feeds.load_sources()]
    return render_digest(digest_date, posts, order, config.MODEL)


def render_digest(
    digest_date: str,
    posts: list[tuple[Article, str | None]],
    source_order: list[str],
    model: str,
) -> str:
    """Lay out the posts as Markdown, grouped by source in the given order."""
    by_source: dict[str, list[tuple[Article, str | None]]] = {}
    for article, summary in posts:
        by_source.setdefault(article.source, []).append((article, summary))
    # A source that is no longer in the list still shows its posts, after the others.
    names = [name for name in source_order if name in by_source]
    names += sorted(set(by_source) - set(names))

    introduction = INTRODUCTION.format(
        posts=len(posts), sources=len(names), model=model
    )
    lines = [f"# AI news digest: {digest_date}", "", introduction, ""]
    for name in names:
        lines += [f"## {name}", ""]
        for article, summary in by_source[name]:
            lines += [_linked_title(article), ""]
            text = summary or _teaser(article)
            if text:
                lines += [text, ""]
    return "\n".join(lines)


def _linked_title(article: Article) -> str:
    # Square brackets inside a link's text break the link, and Discord shows a backslash
    # escape as it is, so they become round brackets.
    label = (article.title or article.url).replace("[", "(").replace("]", ")")
    return f"**[{label}](<{article.url}>)**"


def _teaser(article: Article) -> str:
    """Return the post's own text when it is short enough to read as a teaser."""
    text = plain_text(article.content)
    return text if len(text) < config.SUMMARY_MIN_CHARS else ""
