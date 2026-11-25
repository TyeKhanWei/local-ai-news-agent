"""Score RAG answers with different numbers of chunks (seats), several runs each.

The model's replies vary a little from run to run, so one run per setting can be luck.
This asks the 24 test questions RUNS times for each seat count and prints the average.
Each run takes 5–15 minutes, so a sweep is best started with the Mac plugged in.

Usage: uv run scripts/sweep_seats.py RUNS SEATS [SEATS ...]
Example: uv run scripts/sweep_seats.py 2 5 10
The result is saved in evals/results/.
"""

import json
import sys
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.core import config
from ai_workspace.core.exam import load_exam, take_exam
from ai_workspace.core.storage.database import open_database
from ai_workspace.rag import answer

if len(sys.argv) < 3 or not all(arg.isdigit() for arg in sys.argv[1:]):
    sys.exit("Usage: uv run scripts/sweep_seats.py RUNS SEATS [SEATS ...]")
RUNS, *SEAT_COUNTS = (int(arg) for arg in sys.argv[1:])

exam = load_exam(config.EVALS_DIR / "news_questions.toml")
runs = []
with closing(open_database(config.DATABASE_PATH)) as database:
    for seats in SEAT_COUNTS:
        config.TOP_CHUNKS = seats  # the answer step reads it on every question
        for run in range(1, RUNS + 1):
            marked = list(take_exam(exam, answer.answer, database))
            right = sum(item.correct for item in marked)
            seconds = round(sum(item.seconds for item in marked) / len(marked), 1)
            runs.append(
                {
                    "seats": seats,
                    "run": run,
                    "right": right,
                    "average_seconds": seconds,
                    "answers": {item.question.id: item.correct for item in marked},
                }
            )
            print(
                f"{seats:3} seats, run {run}: {right}/{len(marked)} right,"
                f" {seconds} s an answer",
                flush=True,
            )

print()
for seats in SEAT_COUNTS:
    scores = [run["right"] for run in runs if run["seats"] == seats]
    times = [run["average_seconds"] for run in runs if run["seats"] == seats]
    print(
        f"{seats} seats: {sum(scores) / len(scores):.1f}/{len(exam.questions)} right"
        f" on average ({', '.join(map(str, scores))}),"
        f" {sum(times) / len(times):.1f} s an answer"
    )

run_at = datetime.now(UTC)
folder = config.EVALS_DIR / "results"
folder.mkdir(exist_ok=True)
name = "-".join(map(str, SEAT_COUNTS))
path = folder / f"{run_at:%Y-%m-%d}-seats-{name}-x{RUNS}.json"
summary = {
    "method": "rag",
    "model": config.MODEL,
    "embed_model": config.EMBED_MODEL,
    "asked_on": exam.asked_on.isoformat(),
    "run_at": run_at.isoformat(timespec="seconds"),
    "runs": runs,
}
path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print(f"Saved to {path}")
