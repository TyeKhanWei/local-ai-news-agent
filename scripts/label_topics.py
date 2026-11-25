"""Have the local model give each recent post a topic, such as models or research.

Usage: uv run scripts/label_topics.py
"""

from contextlib import closing

from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.digest.topics import label_topics

labelled = 0
with closing(open_database(config.DATABASE_PATH)) as database:
    for article, topic in label_topics(database):
        labelled += 1
        print(f"{topic:<12}{article.source}: {article.title}", flush=True)

print(f"Topics labelled with {config.MODEL}: {labelled}")
