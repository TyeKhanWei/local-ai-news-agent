"""Have the teacher model give a topic to every post since topics were first labelled.

Usage: uv run scripts/label_with_teacher.py
The teacher is TEACHER_MODEL in config (gemma4:12b). Its labels are what a small model
learns to copy in Phase 4. Each label is saved at once, so the run can be stopped and
started again; posts the teacher already labelled are skipped.
"""

from contextlib import closing

from ai_workspace.core import config, llm
from ai_workspace.core.storage.articles import topics_by_model
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.topics import label_topics
from ai_workspace.finetune.agreement import agreement
from ai_workspace.finetune.split import is_test_post

digest_model = config.TOPIC_MODEL
config.TOPIC_MODEL = config.TEACHER_MODEL
with closing(open_database(config.DATABASE_PATH)) as database:
    for number, (article, topic) in enumerate(
        label_topics(database, config.TEACHER_SINCE), 1
    ):
        print(f"{number:4} {topic:<12}{article.source}: {article.title}", flush=True)
    llm.unload(
        config.TEACHER_MODEL
    )  # a batch is done: free the memory before another model is loaded
    teacher = topics_by_model(database, config.TEACHER_MODEL)
    others = topics_by_model(database, digest_model)

test = sum(map(is_test_post, teacher))
same, both = agreement(teacher, others)
print(f"\nTeacher labels ({config.TEACHER_MODEL}): {len(teacher)}")
print(f"For training: {len(teacher) - test}. Kept apart for testing: {test}.")
if both:
    print(
        f"{digest_model} agrees with the teacher on {same} of {both} posts ({same / both:.0%})."
    )
