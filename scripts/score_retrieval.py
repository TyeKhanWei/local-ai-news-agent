"""Score search by meaning on the test questions: do the closest chunks come from a right source?

This scores the search alone, before any answer is written, so it needs only the
small embedding model and takes seconds.

Usage: uv run scripts/score_retrieval.py
The result is saved in evals/results/.
"""

import json
import time
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.core import config
from ai_workspace.core.exam import includes_source, load_exam, score_by_kind
from ai_workspace.core.storage.database import open_database
from ai_workspace.rag.retrieve import search

exam = load_exam(config.EVALS_DIR / "news_questions.toml")
results, records = [], []
with closing(open_database(config.DATABASE_PATH)) as database:
    for question in exam.questions:
        start = time.perf_counter()
        hits = search(question.question, database, exam.moment, top=config.TOP_CHUNKS)
        seconds = round(time.perf_counter() - start, 2)
        urls = list(
            dict.fromkeys(hit.chunk.article.url for hit in hits)
        )  # in order, once each
        found = includes_source(question, urls)
        if found is not None:
            results.append((question, found))
        records.append(
            {
                "id": question.id,
                "kind": question.kind,
                "found_source": found,
                "top_score": round(hits[0].score, 3) if hits else None,
                "seconds": seconds,
                "titles": [hit.chunk.article.title for hit in hits],
            }
        )
        top = f"{hits[0].score:.2f}" if hits else "-"
        print(
            f"source {found!s:5}  top {top}  {seconds:5.2f} s  {question.id}",
            flush=True,
        )

scores = score_by_kind(results)
run_at = datetime.now(UTC)
folder = config.EVALS_DIR / "results"
folder.mkdir(exist_ok=True)
path = folder / f"{run_at:%Y-%m-%d}-retrieval.json"
summary = {
    "method": "retrieval",
    "embed_model": config.EMBED_MODEL,
    "chunk_words": config.CHUNK_WORDS,
    "chunk_overlap_words": config.CHUNK_OVERLAP_WORDS,
    "top_chunks": config.TOP_CHUNKS,
    "asked_on": exam.asked_on.isoformat(),
    "run_at": run_at.isoformat(timespec="seconds"),
    "found_source": {
        kind: f"{right}/{total}" for kind, (right, total) in scores.items()
    },
    "searches": records,
}
path.write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

print("\nfound a right source in the top", config.TOP_CHUNKS, "chunks:")
print("  ".join(f"{kind} {right}/{total}" for kind, (right, total) in scores.items()))
print(f"Saved to {path}")
