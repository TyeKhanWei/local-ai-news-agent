"""Ask the personal agent a question; it answers by using the workspace's own tools.

Usage: uv run scripts/agent.py "What happened with Nvidia this week?"
The agent can read today's digest, search the saved news, read the stock report and
write notes in data/agent/notes. It cannot read or write anything else, run commands,
or reach email or passwords. Each chat is remembered and recalled by meaning later.
Kopi in Discord answers with the same agent (scripts/chat_bot.py).
"""

import sys
from contextlib import closing
from datetime import UTC, datetime

from ai_workspace.assistant import answer
from ai_workspace.core import config, llm
from ai_workspace.core.storage.database import open_database

if len(sys.argv) != 2:
    sys.exit('Usage: uv run scripts/agent.py "your question"')

with closing(open_database(config.DATABASE_PATH)) as database:
    reply = answer(sys.argv[1], database, datetime.now(UTC))
llm.unload()  # one model at a time: free the chat model when the chat is over
print(reply)
