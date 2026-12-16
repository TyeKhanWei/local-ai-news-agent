from datetime import UTC, datetime, timedelta

from ai_workspace.core import config
from ai_workspace.core.storage.articles import (
    Article,
    save_new_articles,
    save_summary,
    save_topic,
)
from ai_workspace.core.storage.digests import save_brief
from ai_workspace.digest import compose

LONG_TEXT = "<p>" + "Long text. " * 100 + "</p>"


def post(number: int, title: str = "A title", content: str = "") -> Article:
    return Article(
        "Example",
        f"https://example.com/{number}",
        title,
        "2026-11-13T08:00:00",
        content,
    )


def render(posts, overview="", top_urls=(), topics=None, limit=2000):
    return compose.render_digest(
        "2026-11-19",
        posts,
        overview,
        list(top_urls),
        topics or {},
        "model-a",
        limit=limit,
    )


def cards_of(message) -> list:
    return message.get("embeds", [])


def everything_said(messages) -> str:
    return "\n".join(message.get("content", "") for message in messages)


def test_the_first_message_gives_the_date_the_overview_and_the_counts():
    posts = [(post(1), None), (post(2), None)]

    first = render(posts, overview="A big day for models.")[0]

    assert first["content"].startswith("# 📰 AI news · Thu 19 Nov\n")
    assert "**Today in AI**\nA big day for models." in first["content"]
    assert "2 posts from 1 source" in first["content"]
    assert "model-a" in first["content"]


def test_each_top_story_is_its_own_message():
    first, second = post(1, title="First"), post(2, title="Second")
    posts = [(first, "First summary."), (second, None)]
    topics = {first.url: "models", second.url: "research"}

    messages = render(posts, top_urls=[second.url, first.url], topics=topics)

    assert [len(cards_of(message)) for message in messages[1:3]] == [1, 1]
    assert messages[1]["content"] == "## 🔥 Top stories"
    assert messages[2]["content"] == ""  # the heading is said once
    cards = [cards_of(message)[0] for message in messages[1:3]]
    assert [card["title"] for card in cards] == ["Second", "First"]
    assert cards[1] == {
        "author": {"name": "Example"},
        "title": "First",
        "url": first.url,
        "description": "First summary.",
        "color": compose.TOPICS["models"][2],
        "footer": {"text": "🚀 New models"},
    }


def test_a_card_without_a_summary_shows_the_teaser_and_a_long_post_shows_none():
    teaser, long = post(1, content="<p>The teaser.</p>"), post(2, content=LONG_TEXT)

    messages = render([(teaser, None), (long, None)], top_urls=[teaser.url, long.url])

    assert [cards_of(message)[0]["description"] for message in messages[1:3]] == [
        "The teaser.",
        "",
    ]


def test_without_a_brief_there_are_no_cards():
    messages = render([(post(1), None)])

    assert not any("embeds" in message for message in messages)


def test_the_other_posts_are_listed_by_topic_in_a_fixed_order():
    top, model, tool, unknown = post(1), post(2, "M"), post(3, "T"), post(4, "U")
    posts = [(top, None), (unknown, None), (tool, None), (model, None)]
    topics = {top.url: "models", model.url: "models", tool.url: "tools"}

    text = everything_said(render(posts, top_urls=[top.url], topics=topics)[2:])

    assert text.index("## 🚀 New models") < text.index("## 🛠️ Tools & products")
    assert text.index("## 🛠️ Tools & products") < text.index("## 📌 Other")
    assert "- [M](<https://example.com/2>) · Example" in text
    assert "https://example.com/1>" not in text  # already a card


def test_a_long_list_is_split_within_the_limit_losing_and_repeating_nothing():
    posts = [(post(number, f"Title {number}"), None) for number in range(30)]

    messages = render(posts, limit=300)[1:]

    assert len(messages) > 1
    assert all(len(message["content"]) <= 300 for message in messages)
    text = everything_said(messages)
    assert all(text.count(f"[Title {number}]") == 1 for number in range(30))
    assert all(not message["content"].endswith("Other") for message in messages)


def test_square_brackets_in_a_title_become_round_and_a_missing_title_shows_the_address():
    posts = [(post(1, "[News] A title"), None), (post(2, ""), None)]

    text = everything_said(render(posts))

    assert "[(News) A title](<https://example.com/1>)" in text
    assert "[https://example.com/2](<https://example.com/2>)" in text


def test_the_digest_uses_the_saved_brief_and_topics_without_the_model(database):
    an_hour_ago = datetime.now(UTC) - timedelta(hours=1)
    article = Article(
        "Example",
        "https://example.com/a",
        "A title",
        an_hour_ago.isoformat(timespec="seconds"),
        LONG_TEXT,
    )
    save_new_articles(database, [article])
    save_summary(database, article.url, config.MODEL, "The summary.")

    first = compose.build_digest(database, "2026-11-19")
    save_topic(database, article.url, config.TOPIC_MODEL, "tools")
    save_brief(database, "2026-11-19", config.MODEL, "The overview.", [article.url])
    today = compose.build_digest(database, "2026-11-19")
    tomorrow = compose.build_digest(database, "2026-11-20")

    assert "The overview." not in first[0]["content"]
    assert "The overview." in today[0]["content"]
    assert cards_of(today[1])[0]["description"] == "The summary."
    assert cards_of(today[1])[0]["color"] == compose.TOPICS["tools"][2]
    assert today == compose.build_digest(database, "2026-11-19")
    assert "0 posts" in tomorrow[0]["content"]


def test_a_saved_digest_becomes_plain_text():
    messages = [
        {"content": "# AI news"},
        {
            "content": "",
            "embeds": [{"title": "Chips", "description": "Nvidia paused."}],
        },
    ]

    assert compose.digest_text(messages) == "# AI news\nChips: Nvidia paused."
