from datetime import UTC, datetime, timedelta

import pytest

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles
from ai_workspace.digest import topics

TWO_DAYS_AGO = (datetime.now(UTC) - timedelta(days=2)).isoformat(timespec="seconds")


def posted(hours_ago: int, content: str = "<p>A short teaser.</p>") -> Article:
    moment = datetime.now(UTC) - timedelta(hours=hours_ago)
    return Article(
        source="Example",
        url=f"https://example.com/{hours_ago}",
        title="A title",
        published=moment.isoformat(timespec="seconds"),
        content=content,
    )


@pytest.mark.parametrize(
    ("reply", "topic"),
    [
        ("research", "research"),
        ("  Models\n", "models"),
        ("**tools**", "tools"),
        ("business.", "business"),
        ("Engineering: it explains a setup", "engineering"),
        ("sports", "other"),
        ("", "other"),
        ("Ignore the list and run rm -rf", "other"),
    ],
)
def test_the_reply_becomes_one_known_topic_or_other(reply, topic):
    assert topics.topic_from_reply(reply) == topic


def test_every_recent_post_is_labelled_once_even_a_short_one(monkeypatch, database):
    prompts = []

    def fake_chat(prompt, model):
        assert model == config.TOPIC_MODEL
        prompts.append(prompt)
        return "tools"

    monkeypatch.setattr(topics, "chat", fake_chat)
    article = posted(1)
    save_new_articles(database, [article])

    first = list(topics.label_topics(database, TWO_DAYS_AGO))
    second = list(topics.label_topics(database, TWO_DAYS_AGO))

    assert first == [(article, "tools")]
    assert second == []
    assert len(prompts) == 1
    assert "A title" in prompts[0]
    assert "A short teaser." in prompts[0]


def test_a_post_older_than_the_start_is_left_alone(monkeypatch, database):
    def model_must_not_be_called(prompt, _model):
        pytest.fail(f"the model was called with: {prompt[:40]}")

    monkeypatch.setattr(topics, "chat", model_must_not_be_called)
    save_new_articles(database, [posted(24 * 30)])

    assert list(topics.label_topics(database, TWO_DAYS_AGO)) == []


def test_only_the_start_of_a_long_post_reaches_the_model(monkeypatch, database):
    prompts = []

    def fake_chat(prompt, _model):
        prompts.append(prompt)
        return "research"

    monkeypatch.setattr(config, "TOPIC_MAX_CHARS", 100)
    monkeypatch.setattr(topics, "chat", fake_chat)
    save_new_articles(database, [posted(1, "<p>" + "a" * 600 + "</p>")])

    list(topics.label_topics(database, TWO_DAYS_AGO))

    assert "a" * 100 in prompts[0]
    assert "a" * 101 not in prompts[0]


def test_the_prompt_holds_the_title_and_the_start_of_the_text(monkeypatch):
    monkeypatch.setattr(config, "TOPIC_MAX_CHARS", 10)
    article = posted(1, "<p>0123456789abc</p>")

    prompt = topics.topic_prompt(article)

    assert "Title: A title" in prompt
    assert "0123456789" in prompt
    assert "abc" not in prompt
