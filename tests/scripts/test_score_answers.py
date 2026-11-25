import json
import runpy
import sys
from pathlib import Path

import pytest

from ai_workspace.chat import answer as title_match
from ai_workspace.core import config, llm
from ai_workspace.rag import answer as rag

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "score_answers.py")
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


@pytest.mark.parametrize(
    ("method", "module", "other"),
    [("title-match", title_match, rag), ("rag", rag, title_match)],
)
def test_every_question_is_asked_as_of_the_exam_date_and_the_score_is_saved(
    monkeypatch, tmp_path, capsys, method, module, other
):
    asked = []

    def fake_answer(question, database, now):
        database.execute("SELECT 1")  # it gets an open database
        asked.append((question, now.isoformat()))
        return "It made 31 requests.\n-# From X: [T](<https://example.com/grok>)"

    (tmp_path / "news_questions.toml").write_text(EXAM, encoding="utf-8")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(module, "answer", fake_answer)
    monkeypatch.setattr(other, "answer", lambda *_: pytest.fail("wrong method"))
    monkeypatch.setattr(llm, "unload", lambda: None)
    monkeypatch.setattr(sys, "argv", ["score_answers.py", method])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert asked == [
        ("How many requests?", "2026-11-19T00:00:00+00:00"),
        ("Bitcoin price?", "2026-11-19T00:00:00+00:00"),
    ]
    [saved] = (tmp_path / "results").glob(f"*-{method}.json")
    result = json.loads(saved.read_text(encoding="utf-8"))
    assert result["method"] == method
    assert result["scores"] == {"fact": "1/1", "absent": "0/1", "total": "1/2"}
    assert result["answers"][0]["found_source"] is True
    assert "fact 1/1  absent 0/1  total 1/2" in capsys.readouterr().out


def test_an_unknown_method_stops_with_the_usage(monkeypatch, tmp_path):
    (tmp_path / "news_questions.toml").write_text(EXAM, encoding="utf-8")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(title_match, "answer", lambda *_: pytest.fail("asked"))
    monkeypatch.setattr(rag, "answer", lambda *_: pytest.fail("asked"))
    monkeypatch.setattr(sys, "argv", ["score_answers.py", "magic"])

    with pytest.raises(SystemExit, match="Usage"):
        runpy.run_path(SCRIPT, run_name="__main__")


def test_another_model_can_be_scored_and_is_saved_under_its_name(monkeypatch, tmp_path):
    used, unloaded = [], []
    monkeypatch.setattr(config, "MODEL", config.MODEL)  # the script changes it
    (tmp_path / "news_questions.toml").write_text(EXAM, encoding="utf-8")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(rag, "answer", lambda *_: used.append(config.MODEL) or "31")
    monkeypatch.setattr(llm, "unload", lambda: unloaded.append(config.MODEL))
    monkeypatch.setattr(sys, "argv", ["score_answers.py", "rag", "gemma4:12b"])

    runpy.run_path(SCRIPT, run_name="__main__")

    assert used == ["gemma4:12b", "gemma4:12b"]
    assert unloaded == ["gemma4:12b"]  # not left in memory beside Kopi's model
    [saved] = (tmp_path / "results").glob("*-rag-gemma4-12b.json")
    assert json.loads(saved.read_text(encoding="utf-8"))["model"] == "gemma4:12b"
