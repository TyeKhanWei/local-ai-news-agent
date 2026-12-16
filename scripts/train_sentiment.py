"""Have the teacher judge the stock headlines, then train and score the small sentiment model.

Usage: uv run scripts/train_sentiment.py
The teacher (TEACHER_MODEL) labels each headline not labelled yet, saved at once. Every
headline is embedded, the model learns from the training part, and it is scored on the
test part against always giving the commonest answer. The result goes to evals/results/.
"""

import json
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.stocks.sentiment import (
    embed_headlines,
    evaluate,
    label_headlines,
    teacher_examples,
    train,
)

with closing(open_database(config.DATABASE_PATH)) as database:
    labelled = sum(1 for _ in label_headlines(database, config.TEACHER_MODEL))
    llm.unload(config.TEACHER_MODEL)  # one model at a time
    embedded = embed_headlines(database)
    llm.unload(config.EMBED_MODEL)
    parts = teacher_examples(database)

centroids = train(parts["train"])
scores = evaluate(centroids, parts["test"])
right = sum(r for r, _ in scores.values())
total = sum(t for _, t in scores.values())
commonest, commonest_count = Counter(s for _, s in parts["test"]).most_common(1)[0]
print(f"New teacher labels: {labelled}. New embeddings: {embedded}.")
print(f"Trained on {len(parts['train'])} headlines; tested on {total}.")
print(
    f"Agrees with the teacher on {right} of {total} test headlines ({right / total:.0%})."
)
print(
    f"Always saying {commonest} would get {commonest_count} of {total} ({commonest_count / total:.0%})."
)
for sentiment, (got, count) in sorted(scores.items()):
    print(f"  {sentiment:<10}{got:>4} of {count}")

run_at = datetime.now(UTC)
folder = config.EVALS_DIR / "results"
folder.mkdir(exist_ok=True)
path = folder / f"{run_at:%Y-%m-%d}-sentiment.json"
result = {
    "teacher": config.TEACHER_MODEL,
    "embedding_model": config.EMBED_MODEL,
    "model": "nearest average vector per sentiment",
    "run_at": run_at.isoformat(timespec="seconds"),
    "trained_on": len(parts["train"]),
    "agrees": f"{right}/{total}",
    "always_commonest": {
        "sentiment": commonest,
        "agrees": f"{commonest_count}/{total}",
    },
    "by_sentiment": {s: f"{got}/{count}" for s, (got, count) in scores.items()},
}
path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(f"Saved to {path}")
