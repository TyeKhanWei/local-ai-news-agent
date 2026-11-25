"""A Discord bot that answers its owner's questions about the news when they mention it.

The bot keeps a live connection to Discord while it runs. Only messages that
mention the bot reach it, so it needs no access to the rest of the channel.
How a question is answered is handed in when the bot starts, so the bot does not
depend on any one way of searching the news.
"""

import asyncio
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime

import discord

from ai_workspace.chat.resend import asked_day, load_digest, wants_digest
from ai_workspace.core import config
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import rate_digest_message

# Answers a question from the news in the database, as of a moment.
Answer = Callable[[str, sqlite3.Connection, datetime], str]

NO_PINGS = discord.AllowedMentions.none()  # a reply must never ping anyone
GREETING = (
    "hi 👋 Ask me anything about the saved news, like: @Kopi what happened with Nvidia?"
    " Or ask me to resend today's news, yesterday's, or a day's like 18 Nov."
)
NO_DIGEST = "There is no digest to resend yet. The next one goes out after 8:00."
NO_DIGEST_FOR = "I don't have a digest for {day:%a %-d %b}."
MODEL_DOWN = "Sorry, the local model didn't answer. Is Ollama running?"
MESSAGE_LIMIT = 2000  # Discord refuses a longer message
# All the bot needs: see the channel, read the message it is replying to, and reply.
PERMISSIONS = discord.Permissions(
    view_channel=True, send_messages=True, read_message_history=True
)


def should_answer(author_id: int, owner_id: int, mentioned: bool) -> bool:
    """Answer only a message that mentions the bot and comes from its owner."""
    return mentioned and author_id == owner_id


def rating_from_reaction(emoji: str, user_id: int, owner_id: int) -> bool | None:
    """Return True for the owner's 👍, False for their 👎, and None for any other reaction.

    A skin tone is a second character after the emoji, so only the first one is looked at.
    """
    if user_id != owner_id:
        return None
    return {"👍": True, "👎": False}.get(emoji[:1])


def question_from(content: str, bot_id: int) -> str:
    """Return the message without the mention of the bot."""
    for mention in (f"<@{bot_id}>", f"<@!{bot_id}>"):
        content = content.replace(mention, " ")
    return " ".join(content.split())


def reply_to(question: str, answer: Answer) -> str:
    """Answer one question, with its own database connection.

    It runs outside the bot's event loop, so the slow model call never stops the
    bot from talking to Discord.
    """
    if not question:
        return GREETING
    with closing(open_database(config.DATABASE_PATH)) as database:
        try:
            return answer(question, database, datetime.now(UTC))
        except OSError:  # the model could not be reached or timed out
            return MODEL_DOWN


class NewsBot(discord.Client):
    """Listens for mentions from the owner and replies to them."""

    def __init__(self, answer: Answer) -> None:
        super().__init__(intents=discord.Intents.default())
        self.answer = answer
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
            question = question_from(message.content, self.user.id)
            if wants_digest(question, date.today()):
                await self.resend_digest(message)
                return
            async with message.channel.typing():  # "Kopi is typing…" while it thinks
                reply = await asyncio.to_thread(reply_to, question, self.answer)
            await message.reply(reply[:MESSAGE_LIMIT], allowed_mentions=NO_PINGS)
            # Timings only: what was said stays out of the log.
            print(
                f"replied: message reached the bot after {arrived:.2f} s,"
                f" answer took {time.perf_counter() - start:.2f} s,"
                f" connection delay {self.latency:.2f} s",
                flush=True,
            )

    async def on_raw_reaction_add(
        self, payload: discord.RawReactionActionEvent
    ) -> None:
        """Rate the story on a card when the owner reacts to it with 👍 or 👎."""
        useful = rating_from_reaction(
            str(payload.emoji), payload.user_id, self.owner_id
        )
        if useful is None:
            return
        with closing(open_database(config.DATABASE_PATH)) as database:
            rated = rate_digest_message(database, payload.message_id, useful)
        if rated:  # a reaction under any other message is not a rating
            print(f"rated a story: {'useful' if useful else 'not useful'}", flush=True)

    async def resend_digest(self, message: discord.Message) -> None:
        """Post a saved digest again, in the channel the request came from.

        It is the digest of the day the message names, or the newest one.
        """
        day = asked_day(message.content, date.today())
        digest = load_digest(config.DIGEST_DIR, day)
        if digest is None:
            missing = NO_DIGEST if day is None else NO_DIGEST_FOR.format(day=day)
            await message.reply(missing, allowed_mentions=NO_PINGS)
            return
        for part in digest:
            cards = [discord.Embed.from_dict(card) for card in part.get("embeds", [])]
            # Link previews stay off for text, but cards are embeds and must show.
            await message.channel.send(
                part["content"] or None,  # a card with no heading sends no text
                embeds=cards,
                suppress_embeds=not cards,
                allowed_mentions=NO_PINGS,
            )
        print(f"resent the digest: {len(digest)} messages", flush=True)


def run(answer: Answer) -> None:
    """Connect to Discord and answer with `answer` until stopped."""
    NewsBot(answer).run(config.DISCORD_BOT_TOKEN, log_handler=None)
