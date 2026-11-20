import json
import runpy
import sys
from pathlib import Path

import pytest

from ai_workspace.core import config
from ai_workspace.rag import answer

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "sweep_seats.py")
EXAM = """
asked_on = "2026-11-19"

[[question]]
id = "fact-one"
kind = "fact"
question = "How many requests?"
answer = "31 requests."
must_mention = ["31"]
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
def exam_folder(monkeypatch, tmp_path):
    (tmp_path / "news_questions.toml").write_text(EXAM, encoding="utf-8")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    # The script changes the seat count; this puts it back after the test.
    monkeypatch.setattr(config, "TOP_CHUNKS", config.TOP_CHUNKS)
    return tmp_path


def test_each_seat_count_is_scored_the_given_number_of_times(
    monkeypatch, exam_folder, capsys
):
    seen = []

    def fake_answer(*_):
        seen.append(config.TOP_CHUNKS)
        # Right with 8 seats only, so the scores differ by seat count.
        return "31 requests." if config.TOP_CHUNKS == 8 else "Bitcoin is $1."

    monkeypatch.setattr(answer, "answer", fake_answer)
    monkeypatch.setattr(sys, "argv", ["sweep_seats.py", "2", "3", "8"])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert seen == [3, 3, 3, 3, 8, 8, 8, 8]  # 2 questions, 2 runs, each count
    [saved] = (exam_folder / "results").glob("*-seats-3-8-x2.json")
    result = json.loads(saved.read_text(encoding="utf-8"))
    assert result["model"] == config.MODEL
    assert [run["seats"] for run in result["runs"]] == [3, 3, 8, 8]
    assert [run["right"] for run in result["runs"]] == [0, 0, 1, 1]
    assert result["runs"][0]["answers"] == {"fact-one": False, "absent-one": False}
    out = capsys.readouterr().out
    assert "3 seats: 0.0/2 right on average (0, 0)" in out
    assert "8 seats: 1.0/2 right on average (1, 1)" in out


@pytest.mark.usefixtures("exam_folder")
def test_the_seat_counts_and_runs_are_required(monkeypatch):
    monkeypatch.setattr(answer, "answer", lambda *_: pytest.fail("asked"))
    monkeypatch.setattr(sys, "argv", ["sweep_seats.py", "2"])

    with pytest.raises(SystemExit, match="Usage"):
        runpy.run_path(SCRIPT, run_name="__main__")
