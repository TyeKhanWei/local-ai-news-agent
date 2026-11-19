import tomllib
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

QUESTIONS_FILE = Path(__file__).parents[2] / "evals" / "news_questions.toml"
EXAM = tomllib.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
QUESTIONS = EXAM["question"]
KINDS = {"fact", "vague", "multi", "absent"}


def mentions(answer: str, item: str) -> bool:
    return any(option.lower() in answer.lower() for option in item.split("|"))


def test_the_exam_has_a_date_and_20_to_25_questions_with_unique_ids():
    date.fromisoformat(EXAM["asked_on"])
    assert 20 <= len(QUESTIONS) <= 25
    assert max(Counter(question["id"] for question in QUESTIONS).values()) == 1


def test_every_kind_of_question_is_asked_at_least_four_times():
    counts = Counter(question["kind"] for question in QUESTIONS)
    assert set(counts) == KINDS
    assert min(counts.values()) >= 4


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda question: question["id"])
def test_each_question_is_complete_and_its_answer_passes_its_own_check(question):
    assert question["kind"] in KINDS
    assert question["question"].endswith("?")
    assert all(mentions(question["answer"], item) for item in question["must_mention"])
    assert all(url.startswith("https://") for url in question["sources"])
    if question["kind"] == "absent":
        assert question["sources"] == []
        assert question["must_mention"] == []
    else:
        assert question["must_mention"]
        assert len(question["sources"]) >= (2 if question["kind"] == "multi" else 1)
