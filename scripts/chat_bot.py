"""Run the Discord bot: mention it in your server and it replies. Stop it with Ctrl+C.

Usage: uv run scripts/chat_bot.py
The bot is the one behind DISCORD_BOT_TOKEN in the .env file.
"""

import sys

from ai_workspace.chat import bot
from ai_workspace.core import config

if not config.DISCORD_BOT_TOKEN:
    sys.exit("DISCORD_BOT_TOKEN is missing from .env. See .env.example.")
bot.run()
