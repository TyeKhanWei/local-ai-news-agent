from datetime import UTC, datetime, timedelta

import pytest

from ai_workspace.core.storage.articles import Article, save_new_articles, save_summary
from ai_workspace.digest import brief

TODAY = "2026-11-19"


def posted(number: int, title: str) -> Article:
    moment = datetime.now(UTC) - timedelta(hours=number)
    return Article(
        source="Example",
        url=f"https://example.com/{number}",
        title=title,
        published=moment.isoformat(timespec="seconds"),
        content="<p>A short teaser.</p>",
    )


def model_must_not_be_called(prompt):
    pytest.fail(f"the model was called with: {prompt[:40]}")


@pytest.mark.parametrize(
    ("reply", "picked"),
    [
        ("3, 1, 2", [2, 0, 1]),
        ("Top stories: 2 and 4.", [1, 3]),
        ("1, 1, 2", [0, 1]),  # a number given twice counts once
        ("0, 2, 9", [1]),  # numbers outside the list are dropped
        ("1, 2, 3, 4, 5, 6", [0, 1, 2, 3, 4]),  # at most five
        ("none of them", []),
    ],
)
def test_the_reply_becomes_valid_positions_in_the_list(reply, picked):
    assert brief.picks_from_reply(reply, count=6) == picked


@pytest.mark.parametrize(
    ("overview", "trimmed"),
    [
        ("One two. Three four five.", "One two. Three four five."),  # fits
        ("One two. Three four five. Six!", "One two. Three four five."),
        ("One two three four five six. Seven.", "One two three four five six."),
        ("Is GPT-6.2 out? Yes. No way.", "Is GPT-6.2 out? Yes."),  # "6.2" is no end
    ],
)
def test_an_overview_keeps_whole_sentences_up_to_the_word_limit(overview, trimmed):
    # The first sentence stays even when it alone is too long: never cut mid-sentence.
    assert brief.trim_to_words(overview, limit=5) == trimmed


def test_the_brief_is_written_once_and_then_read_back(monkeypatch, database):
    first_post = posted(1, "Small update")
    second_post = posted(2, "Big launch")
    save_new_articles(database, [first_post, second_post])
    save_summary(database, second_post.url, brief.config.MODEL, "A big model came out.")
    prompts = []

    def fake_chat(prompt):
        prompts.append(prompt)
        return (
            "2"
            if len(prompts) == 1
            else "  Today a big model came out. " + "And more. " * 40
        )

    monkeypatch.setattr(brief, "chat", fake_chat)

    overview, top = brief.make_brief(database, TODAY)

    assert overview.startswith("Today a big model came out. And more.")
    assert len(overview.split()) <= brief.config.OVERVIEW_WORDS  # the model ran long
    assert top == [(second_post, "A big model came out.")]
    assert "1. Small update (Example)" in prompts[0]
    assert "2. Big launch (Example)" in prompts[0]
    assert "Big launch (Example): A big model came out." in prompts[1]
    assert "Small update" in prompts[1]

    monkeypatch.setattr(brief, "chat", model_must_not_be_called)
    assert brief.make_brief(database, TODAY) == (overview, top)


def test_a_day_without_posts_needs_no_model(monkeypatch, database):
    monkeypatch.setattr(brief, "chat", model_must_not_be_called)

    assert brief.make_brief(database, TODAY) == ("", [])
