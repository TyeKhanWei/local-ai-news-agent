"""Run the Discord bot: mention it in your server and it replies. Stop it with Ctrl+C.

Kopi answers with RAG: it searches the saved news by meaning and answers from the
closest chunks, citing them. This script is where the bot and the search meet,
so neither imports the other.

Usage: uv run scripts/chat_bot.py
The bot is the one behind DISCORD_BOT_TOKEN in the .env file.
"""

import sys

from ai_workspace.chat import bot
from ai_workspace.core import config
from ai_workspace.rag.answer import answer

if not config.DISCORD_BOT_TOKEN:
    sys.exit("DISCORD_BOT_TOKEN is missing from .env. See .env.example.")
bot.run(answer)
