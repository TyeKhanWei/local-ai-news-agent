"""Run the Discord bot: mention it in your server and it replies. Stop it with Ctrl+C.

Kopi answers with the personal agent: it can read today's digest, search the saved
news by meaning (RAG, with sources), read the stock report and save notes, and it
remembers past chats. Asked for a day's digest, it resends it instead.

Usage: uv run scripts/chat_bot.py
The bot is the one behind DISCORD_BOT_TOKEN in the .env file.
"""

import sys

from ai_workspace.assistant import answer
from ai_workspace.chat import bot
from ai_workspace.core import config

if not config.DISCORD_BOT_TOKEN:
    sys.exit("DISCORD_BOT_TOKEN is missing from .env. See .env.example.")
bot.run(answer)
