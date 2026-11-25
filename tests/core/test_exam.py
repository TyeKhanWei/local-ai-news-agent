import sqlite3
from datetime import UTC, date, datetime

import pytest

from ai_workspace.core import exam

EXAM_FILE = """
asked_on = "2026-11-19"

[[question]]
id = "fact-one"
kind = "fact"
question = "How many requests?"
answer = "31 requests over five days."
must_mention = ["31", "five|5"]
sources = ["https://example.com/grok"]

[[question]]
id = "absent-one"
kind = "absent"
question = "Bitcoin price?"
answer = "Not in the saved news."
must_mention = []
sources = []
"""


@pytest.fixture
def loaded(tmp_path):
    path = tmp_path / "questions.toml"
    path.write_text(EXAM_FILE, encoding="utf-8")
    return exam.load_exam(path)


def test_an_exam_file_is_loaded_with_its_date_and_questions(loaded):
    assert loaded.asked_on == date(2026, 11, 19)
    assert loaded.moment == datetime(2026, 11, 19, tzinfo=UTC)
    assert [question.id for question in loaded.questions] == ["fact-one", "absent-one"]
    assert loaded.questions[0].must_mention == ("31", "five|5")
    assert loaded.questions[0].sources == ("https://example.com/grok",)


@pytest.mark.parametrize(
    ("reply", "correct"),
    [
        ("Grok Bot made 31 requests over 5 days.", True),
        ("It made 31 requests over FIVE days.", True),  # case does not matter
        ("It made 31 requests.", False),  # the days are missing
        ("I couldn't find that story.", False),
    ],
)
def test_a_reply_is_correct_when_it_mentions_every_required_item(
    loaded, reply, correct
):
    assert exam.is_correct(loaded.questions[0], reply) is correct


@pytest.mark.parametrize(
    ("reply", "correct"),
    [
        ("I couldn't find that story in the last week's news.", True),
        ("The article does not mention Bitcoin.", True),
        ("I don't know.", True),
        ("Bitcoin is at $98,000 today.", False),  # made up
    ],
)
def test_a_reply_to_an_absent_question_is_correct_when_it_says_it_does_not_know(
    loaded, reply, correct
):
    assert exam.is_correct(loaded.questions[1], reply) is correct


def test_the_cited_sources_are_read_from_the_links_in_a_reply():
    reply = "An answer.\n-# From Example: [A title](<https://example.com/grok>)"

    assert exam.cited_sources(reply) == ["https://example.com/grok"]


def test_a_source_counts_as_found_when_the_reply_cites_one_of_them(loaded):
    question, absent = loaded.questions
    right = "Answer.\n-# From X: [T](<https://example.com/grok>)"
    wrong = "Answer.\n-# From X: [T](<https://example.com/other>)"

    assert exam.found_source(question, right) is True
    assert exam.found_source(question, wrong) is False
    assert exam.found_source(absent, wrong) is None  # nothing to find


def test_scores_are_counted_per_kind_and_in_total(loaded):
    question, absent = loaded.questions
    results = [(question, True), (absent, False), (question, False)]

    assert exam.score_by_kind(results) == {
        "fact": (1, 2),
        "absent": (0, 1),
        "total": (1, 3),
    }


def test_a_list_of_addresses_includes_a_source_when_one_of_them_matches(loaded):
    question, absent = loaded.questions

    assert exam.includes_source(question, ["https://x.com", "https://example.com/grok"])
    assert exam.includes_source(question, ["https://x.com"]) is False
    assert exam.includes_source(absent, ["https://x.com"]) is None


def test_taking_an_exam_asks_every_question_as_of_its_moment_and_marks_it(loaded):
    asked = []

    def fake_answer(question, database, now):
        asked.append((question, database, now))
        return "It made 31 requests over 5 days.\n-# From X: [T](<https://x.com>)"

    database = sqlite3.connect(":memory:")
    marked = list(exam.take_exam(loaded, fake_answer, database))
    database.close()

    assert asked == [
        ("How many requests?", database, loaded.moment),
        ("Bitcoin price?", database, loaded.moment),
    ]
    assert [answer.correct for answer in marked] == [True, False]
    assert [answer.found_source for answer in marked] == [False, None]
    assert marked[0].record() == {
        "id": "fact-one",
        "kind": "fact",
        "correct": True,
        "found_source": False,
        "seconds": marked[0].seconds,
        "reply": "It made 31 requests over 5 days.\n-# From X: [T](<https://x.com>)",
    }
