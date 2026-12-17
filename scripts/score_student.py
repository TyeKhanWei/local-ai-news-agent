"""Measure how often a model gives the test posts the same topic as the teacher.

Usage: uv run scripts/score_student.py [model]
The model is the fine-tuned student (TUNED_STUDENT_MODEL in config) unless another installed one is named.
It labels every post since TEACHER_SINCE that it has not labelled yet (labels are saved),
but only the posts kept apart for testing are scored. The result is saved in evals/results/.
"""

import json
import sys
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.core import config, llm
from ai_workspace.core.storage.articles import topics_by_model
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.topics import label_topics
from ai_workspace.finetune.agreement import (
    agreement,
    agreement_by_topic,
    always_commonest,
    only_test_posts,
)

if len(sys.argv) > 2:
    sys.exit("Usage: uv run scripts/score_student.py [model]")
model = sys.argv[1] if len(sys.argv) == 2 else config.TUNED_STUDENT_MODEL
config.TOPIC_MODEL = model  # label_topics labels with the topic model

with closing(open_database(config.DATABASE_PATH)) as database:
    labelled = sum(1 for _ in label_topics(database, config.TEACHER_SINCE))
    llm.unload(model)  # a batch is done: free the memory before another model is loaded
    teacher = only_test_posts(topics_by_model(database, config.TEACHER_MODEL))
    student = topics_by_model(database, model)

same, total = agreement(teacher, student)
lazy_topic, lazy_right, lazy_total = always_commonest(teacher)
by_topic = agreement_by_topic(teacher, student)
print(f"New labels from {model}: {labelled}")
print(f"Agrees with the teacher on {same} of {total} test posts ({same / total:.0%}).")
print(
    f"Always saying {lazy_topic} would get {lazy_right} of {lazy_total} ({lazy_right / lazy_total:.0%})."
)
for topic, (right, count) in sorted(by_topic.items(), key=lambda item: -item[1][1]):
    print(f"  {topic:<12}{right:>4} of {count}")

run_at = datetime.now(UTC)
folder = config.EVALS_DIR / "results"
folder.mkdir(exist_ok=True)
path = folder / f"{run_at:%Y-%m-%d}-topics-{model.replace(':', '-')}.json"
result = {
    "model": model,
    "teacher": config.TEACHER_MODEL,
    "run_at": run_at.isoformat(timespec="seconds"),
    "agrees": f"{same}/{total}",
    "always_commonest": {"topic": lazy_topic, "agrees": f"{lazy_right}/{lazy_total}"},
    "by_topic": {
        topic: f"{right}/{count}" for topic, (right, count) in by_topic.items()
    },
}
path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(f"Saved to {path}")
