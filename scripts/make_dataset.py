"""Write the fine-tuning examples: the topic prompt for each post, answered with the teacher's topic.

Usage: uv run scripts/make_dataset.py
Training and validation posts go to data/finetune/train.jsonl and valid.jsonl. Test posts
are left out, so the model never sees them before it is measured.
"""

from collections import Counter
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.core import config
from ai_workspace.core.storage.articles import articles_between, topics_by_model
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.topics import topic_prompt
from ai_workspace.finetune.dataset import chat_example, write_examples
from ai_workspace.finetune.split import part_of

with closing(open_database(config.DATABASE_PATH)) as database:
    teacher = topics_by_model(database, config.TEACHER_MODEL)
    articles = articles_between(
        database, config.TEACHER_SINCE, datetime.now(UTC).isoformat()
    )

parts: dict[str, list] = {"train": [], "valid": []}
topics: dict[str, Counter] = {"train": Counter(), "valid": Counter()}
for article in articles:
    part = part_of(article.url)
    if article.url in teacher and part in parts:
        parts[part].append(chat_example(topic_prompt(article), teacher[article.url]))
        topics[part][teacher[article.url]] += 1

config.FINETUNE_DIR.mkdir(parents=True, exist_ok=True)
for part, examples in parts.items():
    write_examples(config.FINETUNE_DIR / f"{part}.jsonl", examples)
    mix = ", ".join(f"{topic} {count}" for topic, count in topics[part].most_common())
    print(f"{part}: {len(examples)} examples ({mix})")
print(f"Written to {config.FINETUNE_DIR}")
