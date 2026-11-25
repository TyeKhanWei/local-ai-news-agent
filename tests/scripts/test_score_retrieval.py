import json
import runpy
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.core.storage.chunks import Chunk
from ai_workspace.rag import retrieve
from ai_workspace.rag.retrieve import Hit

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "score_retrieval.py")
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


def hit(url: str, score: float) -> Hit:
    article = Article("Example", url, "A title", None, "")
    return Hit(Chunk(article, 0, "text", [1.0]), score)


def test_each_question_is_searched_as_of_the_exam_date_and_the_result_is_saved(
    monkeypatch, tmp_path, capsys
):
    searched = []

    def fake_search(question, database, until, top):
        database.execute("SELECT 1")  # it gets an open database
        searched.append((question, until.isoformat(), top))
        return [
            hit("https://example.com/other", 0.7),
            hit("https://example.com/grok", 0.6),
        ]

    (tmp_path / "news_questions.toml").write_text(EXAM, encoding="utf-8")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(retrieve, "search", fake_search)

    runpy.run_path(SCRIPT, run_name="__main__")

    assert searched[0] == (
        "How many requests?",
        "2026-11-19T00:00:00+00:00",
        config.TOP_CHUNKS,
    )
    [saved] = (tmp_path / "results").glob("*-retrieval.json")
    result = json.loads(saved.read_text(encoding="utf-8"))
    assert result["found_source"] == {
        "fact": "1/1",
        "total": "1/1",
    }  # absent has nothing to find
    assert result["searches"][1]["found_source"] is None
    assert result["searches"][1]["top_score"] == 0.7
    assert "fact 1/1  total 1/1" in capsys.readouterr().out
