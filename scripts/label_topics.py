"""Have the topic model give each recent post a topic, such as models or research.

Usage: uv run scripts/label_topics.py
"""

from contextlib import closing
from datetime import UTC, datetime, timedelta

from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.topics import label_topics

labelled = 0
since = datetime.now(UTC) - timedelta(days=config.RECENT_DAYS)
with closing(open_database(config.DATABASE_PATH)) as database:
    for article, topic in label_topics(database, since.isoformat(timespec="seconds")):
        labelled += 1
        print(f"{topic:<12}{article.source}: {article.title}", flush=True)
llm.unload(config.TOPIC_MODEL)  # free the memory before the chat model is loaded

print(f"Topics labelled with {config.TOPIC_MODEL}: {labelled}")
