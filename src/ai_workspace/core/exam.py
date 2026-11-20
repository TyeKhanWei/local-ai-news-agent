"""Mark answers to the test questions in evals/: the same exam for every search method."""

import re
import sqlite3
import tomllib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from pathlib import Path
from time import perf_counter

# Ways a reply says the news does not hold the answer: right for an "absent" question.
DOES_NOT_KNOW = (
    "couldn't find",
    "could not find",
    "don't know",
    "do not know",
    "not in the",
    "no information",
    "does not mention",
    "doesn't mention",
    "does not say",
    "doesn't say",
    "does not contain",
    "doesn't contain",
    "not mentioned",
)


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # fact, vague, multi or absent
    question: str
    answer: str
    must_mention: tuple[str, ...]  # each must appear; "a|b" accepts either
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Exam:
    asked_on: date  # "this week" in a question means the week before this day
    questions: list[Question]

    @property
    def moment(self) -> datetime:
        """The time the questions are asked: the start of asked_on, so later news never counts."""
        return datetime.combine(self.asked_on, time(), UTC)


def load_exam(path: Path) -> Exam:
    """Read an exam file of test questions."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    questions = [
        Question(
            id=item["id"],
            kind=item["kind"],
            question=item["question"],
            answer=item["answer"],
            must_mention=tuple(item["must_mention"]),
            sources=tuple(item["sources"]),
        )
        for item in data["question"]
    ]
    return Exam(date.fromisoformat(data["asked_on"]), questions)


def is_correct(question: Question, reply: str) -> bool:
    """Mark one reply: it names every required item, or for an absent question, says it does not know."""
    text = reply.lower()
    if question.kind == "absent":
        return any(phrase in text for phrase in DOES_NOT_KNOW)
    return all(
        any(option.lower() in text for option in item.split("|"))
        for item in question.must_mention
    )


def cited_sources(reply: str) -> list[str]:
    """Return the web addresses a reply links to, written as <https://...>."""
    return re.findall(r"<(https://[^>\s]+)>", reply)


def found_source(question: Question, reply: str) -> bool | None:
    """Say whether the reply cites one of the question's sources; None when there is none to find."""
    return includes_source(question, cited_sources(reply))


def includes_source(question: Question, urls: list[str]) -> bool | None:
    """Say whether the addresses include one of the question's sources; None when there is none to find."""
    if not question.sources:
        return None
    return bool(set(urls) & set(question.sources))


@dataclass(frozen=True)
class Marked:
    """One reply to a test question, with its marks and how long it took."""

    question: Question
    reply: str
    correct: bool
    found_source: bool | None
    seconds: float

    def record(self) -> dict:
        """The reply as it is saved in a result file."""
        return {
            "id": self.question.id,
            "kind": self.question.kind,
            "correct": self.correct,
            "found_source": self.found_source,
            "seconds": self.seconds,
            "reply": self.reply,
        }


def take_exam(
    exam: Exam,
    answer: Callable[[str, sqlite3.Connection, datetime], str],
    database: sqlite3.Connection,
) -> Iterator[Marked]:
    """Ask every question as of the exam's moment and mark each reply as it comes."""
    for question in exam.questions:
        start = perf_counter()
        reply = answer(question.question, database, exam.moment)
        seconds = round(perf_counter() - start, 1)
        yield Marked(
            question,
            reply,
            is_correct(question, reply),
            found_source(question, reply),
            seconds,
        )


def score_by_kind(results: list[tuple[Question, bool]]) -> dict[str, tuple[int, int]]:
    """Count right answers and questions for each kind, in order of first appearance, then in total."""
    scores: dict[str, tuple[int, int]] = {}
    for question, correct in results:
        right, total = scores.get(question.kind, (0, 0))
        scores[question.kind] = (right + correct, total + 1)
    scores["total"] = (
        sum(right for right, _ in scores.values()),
        sum(total for _, total in scores.values()),
    )
    return scores
