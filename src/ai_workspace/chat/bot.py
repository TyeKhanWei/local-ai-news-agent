"""A Discord bot that answers its owner when they mention it.

The bot keeps a live connection to Discord while it runs. Only messages that
mention the bot reach it, so it needs no access to the rest of the channel.
"""

import time
from datetime import UTC, datetime

import discord

from ai_workspace.core import config

NO_PINGS = discord.AllowedMentions.none()  # a reply must never ping anyone
GREETING = "hi 👋"
# All the bot needs: see the channel, read the message it is replying to, and reply.
PERMISSIONS = discord.Permissions(
    view_channel=True, send_messages=True, read_message_history=True
)


def should_answer(author_id: int, owner_id: int, mentioned: bool) -> bool:
    """Answer only a message that mentions the bot and comes from its owner."""
    return mentioned and author_id == owner_id


class NewsBot(discord.Client):
    """Listens for mentions from the owner and replies to them."""

    def __init__(self) -> None:
        super().__init__(intents=discord.Intents.default())
        self.owner_id = 0

    async def on_ready(self) -> None:
        # The owner is whoever created the bot on Discord's developer site.
        self.owner_id = (await self.application_info()).owner.id
        print(f"Connected to Discord as {self.user}", flush=True)
        if not self.guilds and self.user is not None:
            link = discord.utils.oauth_url(self.user.id, permissions=PERMISSIONS)
            print(f"Not in any server yet. Invite it with: {link}", flush=True)

    async def on_message(self, message: discord.Message) -> None:
        if self.user is None:
            return
        mentioned = self.user in message.mentions
        if should_answer(message.author.id, self.owner_id, mentioned):
            arrived = (datetime.now(UTC) - message.created_at).total_seconds()
            start = time.perf_counter()
            await message.reply(GREETING, allowed_mentions=NO_PINGS)
            # Timings only: what was said stays out of the log.
            print(
                f"replied: message reached the bot after {arrived:.2f} s,"
                f" reply took {time.perf_counter() - start:.2f} s,"
                f" connection delay {self.latency:.2f} s",
                flush=True,
            )


def run() -> None:
    """Connect to Discord and answer until stopped."""
    NewsBot().run(config.DISCORD_BOT_TOKEN, log_handler=None)
