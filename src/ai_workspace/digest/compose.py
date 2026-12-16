"""The compose step of the digest: lay out the day's posts as Discord messages.

The first message gives the overview, then each top story is a card in a message
of its own (so one 👍 or 👎 rates one story), and the rest list the other posts by
topic, one line each.
"""

import sqlite3
from datetime import UTC, date, datetime, timedelta
from typing import Any, NotRequired, TypedDict

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.core.storage.digests import (
    claim_posts_for_digest,
    load_brief,
    topics_for_digest,
)
from ai_workspace.core.text import plain_text

type Card = dict[str, object]  # one Discord embed
type Post = tuple[Article, str | None]  # a post and its summary, if it has one


class Message(TypedDict):
    """One Discord message: its text and, for the top stories, its cards."""

    content: str
    embeds: NotRequired[list[Card]]


MESSAGE_LIMIT = 2000  # Discord refuses a longer message
CARD_TEXT_LIMIT = 500  # keeps five cards well inside Discord's 6,000 characters

# Each topic's emoji, heading and card colour, in the order the list shows them.
TOPICS = {
    "models": ("🚀", "New models", 0x5865F2),
    "tools": ("🛠️", "Tools & products", 0x57F287),
    "research": ("🔬", "Research", 0xFEE75C),
    "business": ("💼", "Business & policy", 0xEB459E),
    "engineering": ("⚙️", "Engineering", 0xE67E22),
    "other": ("📌", "Other", 0x95A5A6),
}


def build_digest(database: sqlite3.Connection, digest_date: str) -> list[Message]:
    """Return the day's digest as Discord messages, and record which posts went into it.

    The overview, top stories and topics are read from the database: this step never calls the model.
    """
    since = datetime.now(UTC) - timedelta(days=config.RECENT_DAYS)
    posts = claim_posts_for_digest(
        database, digest_date, since.isoformat(timespec="seconds"), config.MODEL
    )
    overview, top_urls = load_brief(database, digest_date, config.MODEL) or ("", [])
    topics = topics_for_digest(database, digest_date, config.TOPIC_MODEL)
    return render_digest(digest_date, posts, overview, top_urls, topics, config.MODEL)


def render_digest(
    digest_date: str,
    posts: list[Post],
    overview: str,
    top_urls: list[str],
    topics: dict[str, str],
    model: str,
    limit: int = MESSAGE_LIMIT,
) -> list[Message]:
    """Lay out the posts: overview first, then one card per top story, then the rest by topic."""
    messages: list[Message] = [
        {"content": _opening(digest_date, posts, overview, model)}
    ]

    by_url = {article.url: (article, summary) for article, summary in posts}
    top = [by_url[url] for url in top_urls if url in by_url]
    if top:
        for rank, post in enumerate(top):
            card = _card(post, topics.get(post[0].url, "other"))
            # The heading is said once, with the first card.
            heading = "## 🔥 Top stories" if rank == 0 else ""
            messages.append({"content": heading, "embeds": [card]})

    by_topic: dict[str, list[Article]] = {}
    for article, _ in posts:
        if article.url not in top_urls:
            topic = topics.get(article.url, "other")
            by_topic.setdefault(topic if topic in TOPICS else "other", []).append(
                article
            )
    # A heading travels with its first line, so it never ends a message alone.
    units: list[str] = []
    for topic, (emoji, heading, _) in TOPICS.items():
        lines = [_list_line(article) for article in by_topic.get(topic, [])]
        if lines:
            units += [f"## {emoji} {heading}\n{lines[0]}", *lines[1:]]
    messages += [Message(content=text) for text in _pack(units, limit)]
    return messages


def _opening(digest_date: str, posts: list[Post], overview: str, model: str) -> str:
    day = date.fromisoformat(digest_date)
    sources = len({article.source for article, _ in posts})
    lines = [f"# 📰 AI news · {day:%a} {day.day} {day:%b}"]
    if overview:
        lines += ["**Today in AI**", overview]
    lines.append(
        f"-# {len(posts)} posts from {sources} source{'' if sources == 1 else 's'}."
        f" Summaries by the local model ({model}) can get details wrong, so open the link."
    )
    return "\n".join(lines)


def _card(post: Post, topic: str) -> Card:
    article, summary = post
    emoji, heading, colour = TOPICS.get(topic, TOPICS["other"])
    text = summary or _teaser(article)
    if len(text) > CARD_TEXT_LIMIT:
        text = text[: CARD_TEXT_LIMIT - 1] + "…"
    return {
        "author": {"name": article.source[:256]},
        "title": (article.title or article.url)[:256],
        "url": article.url,
        "description": text,
        "color": colour,
        "footer": {"text": f"{emoji} {heading}"},
    }


def _list_line(article: Article) -> str:
    # Square brackets inside a link's text break the link, and Discord shows a backslash
    # escape as it is, so they become round brackets.
    label = (article.title or article.url).replace("[", "(").replace("]", ")")
    return f"- [{label}](<{article.url}>) · {article.source}"


def _pack(units: list[str], limit: int) -> list[str]:
    """Join the units into as few messages as fit, each no longer than the limit."""
    messages: list[str] = []
    for unit in (unit[:limit] for unit in units):
        if messages and len(messages[-1]) + 1 + len(unit) <= limit:
            messages[-1] += "\n" + unit
        else:
            messages.append(unit)
    return messages


def _teaser(article: Article) -> str:
    """Return the post's own text when it is short enough to read as a teaser."""
    text = plain_text(article.content)
    return text if len(text) < config.SUMMARY_MIN_CHARS else ""


def digest_text(messages: list[dict[str, Any]]) -> str:
    """Return a saved digest, as read back from its file, as plain text: each message and card."""
    parts = []
    for message in messages:
        if message.get("content"):
            parts.append(message["content"])
        parts.extend(
            f"{card.get('title', '')}: {card.get('description', '')}"
            for card in message.get("embeds", [])
        )
    return "\n".join(parts)
