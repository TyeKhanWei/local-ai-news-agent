from datetime import UTC, datetime

import pytest

from ai_workspace.core.storage.articles import Article
from ai_workspace.core.storage.chunks import Chunk
from ai_workspace.rag import answer
from ai_workspace.rag.retrieve import Hit

UNTIL = datetime(2026, 11, 19, tzinfo=UTC)


def hit(name: str, text: str, published: str | None = "2026-11-17T09:00:00+00:00"):
    article = Article("Example", f"https://example.com/{name}", name, published, "")
    return Hit(Chunk(article, 0, text, [1.0]), 0.8)


CEO = hit("Huang steps down", "Jensen Huang will not return as CEO.")
CEO_LATER = hit("Huang steps down", "The board met on Sunday.")  # same article
PETITION = hit("A petition", "Staff signed a petition.", published=None)


def test_the_prompt_numbers_each_excerpt_with_its_source_and_date():
    prompt = answer.build_prompt("Why did Huang leave?", [CEO, PETITION])

    assert "Question: Why did Huang leave?" in prompt
    assert (
        "[1] Example, 2026-11-17: Huang steps down\nJensen Huang will not return as CEO."
        in prompt
    )
    assert "[2] Example, no date: A petition\nStaff signed a petition." in prompt


def test_the_sources_are_the_articles_the_reply_cites_once_each_in_order():
    reply = "He left [3]. The board decided [1][2]. Staff protested [3]."

    sources = answer.cited_articles(reply, [CEO, CEO_LATER, PETITION])

    assert [article.title for article in sources] == ["A petition", "Huang steps down"]


def test_numbers_that_are_not_excerpts_are_not_sources():
    assert answer.cited_articles("See [0], [9] and [x].", [CEO]) == []


def test_an_answer_ends_with_links_to_the_cited_articles(monkeypatch, database):
    prompts = []
    monkeypatch.setattr(answer, "search", lambda *_, **__: [CEO, PETITION])
    monkeypatch.setattr(
        answer, "chat", lambda prompt: prompts.append(prompt) or " He left [1]. "
    )

    reply = answer.answer("Why did Huang leave?", database, UNTIL)

    assert len(prompts) == 1
    assert reply == (
        "He left [1].\n"
        "-# [1] From Example: [Huang steps down](<https://example.com/Huang steps down>)"
    )


def test_an_article_behind_two_excerpts_is_linked_with_its_first_number(
    monkeypatch, database
):
    monkeypatch.setattr(answer, "search", lambda *_, **__: [CEO, CEO_LATER])
    monkeypatch.setattr(answer, "chat", lambda _: "The board met [2].")

    reply = answer.answer("When did the board meet?", database, UNTIL)

    assert reply.endswith(
        "-# [1] From Example: [Huang steps down](<https://example.com/Huang steps down>)"
    )


def test_a_reply_that_cites_nothing_gets_no_links(monkeypatch, database):
    monkeypatch.setattr(answer, "search", lambda *_, **__: [CEO])
    monkeypatch.setattr(
        answer, "chat", lambda _: "I couldn't find that in the saved news."
    )

    assert answer.answer("Bitcoin price?", database, UNTIL) == (
        "I couldn't find that in the saved news."
    )


def test_nothing_is_asked_when_no_excerpt_is_found(monkeypatch, database):
    monkeypatch.setattr(answer, "search", lambda *_, **__: [])
    monkeypatch.setattr(answer, "chat", lambda _: pytest.fail("model called"))

    assert answer.answer("Anything?", database, UNTIL) == answer.NOT_FOUND
