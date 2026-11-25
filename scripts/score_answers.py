"""Score one way of answering on the test questions, so methods compare on the same exam.

title-match: today's Kopi, which finds one story by its title words (the baseline).
rag: search by meaning, then answer from the closest chunks with citations.
Each question goes through the local model, so a run takes several minutes.

Usage: uv run scripts/score_answers.py title-match|rag
The result is saved in evals/results/.
"""

import json
import sys
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.chat import answer as title_match
from ai_workspace.core import config
from ai_workspace.core.exam import load_exam, score_by_kind, take_exam
from ai_workspace.core.storage.database import open_database
from ai_workspace.rag import answer as rag

METHODS = {"title-match": title_match, "rag": rag}
if len(sys.argv) != 2 or sys.argv[1] not in METHODS:
    sys.exit(f"Usage: uv run scripts/score_answers.py {'|'.join(METHODS)}")
METHOD = sys.argv[1]

exam = load_exam(config.EVALS_DIR / "news_questions.toml")
results, records = [], []
with closing(open_database(config.DATABASE_PATH)) as database:
    for marked in take_exam(exam, METHODS[METHOD].answer, database):
        results.append((marked.question, marked.correct))
        records.append(marked.record())
        mark = "right" if marked.correct else "wrong"
        print(
            f"{mark:6}{marked.seconds:6.1f} s  source {marked.found_source}"
            f"  {marked.question.id}",
            flush=True,
        )

scores = score_by_kind(results)
run_at = datetime.now(UTC)
folder = config.EVALS_DIR / "results"
folder.mkdir(exist_ok=True)
path = folder / f"{run_at:%Y-%m-%d}-{METHOD}.json"
summary = {
    "method": METHOD,
    "model": config.MODEL,
    **(
        {"embed_model": config.EMBED_MODEL, "top_chunks": config.TOP_CHUNKS}
        if METHOD == "rag"
        else {}
    ),
    "asked_on": exam.asked_on.isoformat(),
    "run_at": run_at.isoformat(timespec="seconds"),
    "scores": {kind: f"{right}/{total}" for kind, (right, total) in scores.items()},
    "answers": records,
}
path.write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

print(
    "\n"
    + "  ".join(f"{kind} {right}/{total}" for kind, (right, total) in scores.items())
)
print(f"Saved to {path}")
