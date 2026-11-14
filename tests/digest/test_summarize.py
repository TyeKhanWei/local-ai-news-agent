from datetime import UTC, datetime, timedelta

import pytest

from ai_workspace.core import config
from ai_workspace.core.storage import Article, save_new_articles
from ai_workspace.digest import summarize

LONG_TEXT = "<p>" + "Real news text. " * 40 + "</p>"


def posted(hours_ago: int, content: str) -> Article:
    moment = datetime.now(UTC) - timedelta(hours=hours_ago)
    return Article(
        source="Example",
        url=f"https://example.com/{hours_ago}",
        title="A title",
        published=moment.isoformat(timespec="seconds"),
        content=content,
    )


def model_must_not_be_called(prompt):
    pytest.fail(f"the model was called with: {prompt[:40]}")


def test_plain_text_keeps_the_words_and_drops_the_markup():
    html = "<p>Model <b>re</b>leased &amp; tested.</p><p>Second&nbsp;paragraph.</p>"

    assert summarize.plain_text(html) == "Model released & tested. Second paragraph."


def test_plain_text_drops_scripts_and_styles():
    html = "<style>p {color: red}</style><p>Kept.</p><script>alert('x')</script>"

    assert summarize.plain_text(html) == "Kept."


def test_plain_text_drops_the_line_a_feed_adds_after_the_post():
    html = (
        "<p>The real teaser.</p>"
        '<p>The article <a href="https://example.com/a">A title</a> appeared first on'
        ' <a href="https://example.com">Example</a>.</p>'
    )

    assert summarize.plain_text(html) == "The real teaser."


def test_plain_text_keeps_an_ordinary_sentence_that_starts_the_same_way():
    assert (
        summarize.plain_text("<p>The post office reopened.</p>")
        == "The post office reopened."
    )


def test_a_recent_article_with_enough_text_is_summarized_once(monkeypatch, database):
    prompts = []

    def fake_chat(prompt):
        prompts.append(prompt)
        return "  A summary.  "

    monkeypatch.setattr(summarize, "chat", fake_chat)
    article = posted(1, LONG_TEXT)
    save_new_articles(database, [article])

    first = list(summarize.summarize_news(database))
    second = list(summarize.summarize_news(database))

    assert first == [(article, "A summary.")]
    assert second == []
    assert len(prompts) == 1
    assert "A title" in prompts[0]
    assert "Real news text." in prompts[0]


def test_a_teaser_is_not_sent_to_the_model(monkeypatch, database):
    monkeypatch.setattr(summarize, "chat", model_must_not_be_called)
    save_new_articles(database, [posted(1, "<p>Only a short teaser.</p>")])

    assert list(summarize.summarize_news(database)) == []


def test_an_old_article_is_left_alone(monkeypatch, database):
    monkeypatch.setattr(summarize, "chat", model_must_not_be_called)
    save_new_articles(database, [posted(24 * 30, LONG_TEXT)])

    assert list(summarize.summarize_news(database)) == []


def test_a_long_article_is_cut_before_it_reaches_the_model(monkeypatch, database):
    prompts = []

    def fake_chat(prompt):
        prompts.append(prompt)
        return "A summary."

    monkeypatch.setattr(config, "SUMMARY_MAX_CHARS", 100)
    monkeypatch.setattr(summarize, "chat", fake_chat)
    save_new_articles(database, [posted(1, "<p>" + "a" * 600 + "</p>")])

    list(summarize.summarize_news(database))

    assert "a" * 100 in prompts[0]
    assert "a" * 101 not in prompts[0]
