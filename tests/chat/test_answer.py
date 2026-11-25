from datetime import UTC, datetime, timedelta

import pytest

from ai_workspace.chat import answer
from ai_workspace.core import web
from ai_workspace.core.storage.articles import Article, save_new_articles

LONG = "<p>" + "Nvidia named a new chief executive. " * 30 + "</p>"


def story(number: int, title: str, content: str = LONG, source="TechCrunch AI"):
    moment = datetime.now(UTC) - timedelta(hours=number)
    return Article(
        source,
        f"https://example.com/{number}",
        title,
        moment.isoformat(timespec="seconds"),
        content,
    )


NVIDIA = story(1, "Nvidia’s board will not reappoint Jensen Huang as CEO")
GPT = story(2, "OpenAI launches GPT-6.2 Astra and Sol", source="OpenAI news")
STORIES = [NVIDIA, GPT]


def no_download(url):
    pytest.fail(f"downloaded {url}")


def model_must_not_be_called(prompt):
    pytest.fail(f"the model was called with: {prompt[:40]}")


@pytest.mark.parametrize(
    ("question", "found"),
    [
        ("give me the details of the Jensen Huang story", NVIDIA),
        ("what is new in GPT-6.2?", GPT),
        ("anything from OpenAI news today?", GPT),  # the source counts too
        ("tell me more about the weather", None),
        ("give me the details of this news", None),  # only filler words
        ("can you resend today's news??", None),  # the "s" of today's is not a word
    ],
)
def test_the_story_with_the_most_words_in_common_is_found(question, found):
    assert answer.find_story(question, STORIES) == found


def test_on_a_tie_the_newest_story_wins():
    older = story(5, "Nvidia earnings beat expectations")

    assert answer.find_story("nvidia", [NVIDIA, older]) == NVIDIA


def test_a_post_with_enough_text_is_read_from_the_database(monkeypatch):
    monkeypatch.setattr(web, "download", no_download)

    assert answer.article_text(NVIDIA).startswith("Nvidia named a new chief")


def test_for_a_teaser_the_web_page_is_read_instead(monkeypatch):
    teaser = story(3, "A title", content="<p>Only a teaser.</p>")
    page = "<nav>Menu</nav><p>" + "The whole story. " * 40 + "</p>"

    def fake_download(url):
        assert url == teaser.url
        return page.encode()

    monkeypatch.setattr(web, "download", fake_download)

    assert answer.article_text(teaser).startswith("The whole story.")


def test_when_the_page_cannot_be_read_the_teaser_is_used(monkeypatch):
    teaser = story(3, "A title", content="<p>Only a teaser.</p>")

    def site_down(url):
        raise TimeoutError(url)

    monkeypatch.setattr(web, "download", site_down)

    assert answer.article_text(teaser) == "Only a teaser."


def test_the_answer_comes_from_the_model_with_a_link_to_the_story(
    monkeypatch, database
):
    prompts = []

    def fake_chat(prompt):
        prompts.append(prompt)
        return "  Huang will not return.  "

    save_new_articles(database, STORIES)
    monkeypatch.setattr(answer, "chat", fake_chat)

    reply = answer.answer(
        "details of the Jensen Huang story?", database, datetime.now(UTC)
    )

    assert reply == (
        "Huang will not return.\n"
        f"-# From TechCrunch AI: [{NVIDIA.title}](<{NVIDIA.url}>)"
    )
    assert "details of the Jensen Huang story?" in prompts[0]
    assert "Nvidia named a new chief executive." in prompts[0]


def test_when_no_story_matches_the_model_is_not_asked(monkeypatch, database):
    save_new_articles(database, STORIES)
    monkeypatch.setattr(answer, "chat", model_must_not_be_called)

    assert (
        answer.answer("how is the weather?", database, datetime.now(UTC))
        == answer.NOT_FOUND
    )


def test_only_stories_from_the_week_before_the_given_time_are_searched(
    monkeypatch, database
):
    save_new_articles(database, STORIES)  # both published in the last few hours
    monkeypatch.setattr(answer, "chat", model_must_not_be_called)
    a_month_ago = datetime.now(UTC) - timedelta(days=30)

    assert answer.answer("Jensen Huang", database, a_month_ago) == answer.NOT_FOUND
