from collections import Counter
from pathlib import Path

import pytest

from ai_workspace.core.exam import is_correct, load_exam

EXAM = load_exam(Path(__file__).parents[2] / "evals" / "news_questions.toml")
KINDS = {"fact", "vague", "multi", "absent"}


def test_the_exam_has_20_to_25_questions_with_unique_ids():
    assert 20 <= len(EXAM.questions) <= 25
    assert max(Counter(question.id for question in EXAM.questions).values()) == 1


def test_every_kind_of_question_is_asked_at_least_four_times():
    counts = Counter(question.kind for question in EXAM.questions)
    assert set(counts) == KINDS
    assert min(counts.values()) >= 4


@pytest.mark.parametrize("question", EXAM.questions, ids=lambda question: question.id)
def test_each_question_is_complete_and_its_answer_passes_its_own_check(question):
    assert question.kind in KINDS
    assert question.question.endswith("?")
    assert all(url.startswith("https://") for url in question.sources)
    if question.kind == "absent":
        assert question.sources == ()
        assert question.must_mention == ()
    else:
        assert is_correct(question, question.answer)
        assert len(question.sources) >= (2 if question.kind == "multi" else 1)
