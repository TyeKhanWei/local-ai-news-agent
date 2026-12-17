"""Post messages to the Discord channel behind the webhook in .env: the digest and the stock report."""

import json
import time
import urllib.request
from collections.abc import Iterator, Mapping, Sequence

from ai_workspace.core import config

WEBHOOK_PREFIX = "https://discord.com/api/webhooks/"
NO_LINK_PREVIEWS = 4  # Discord's SUPPRESS_EMBEDS flag: no preview card under each link


def send_to_discord(messages: Sequence[Mapping[str, object]]) -> Iterator[int]:
    """Post the messages, in order, to the Discord channel behind the webhook in .env.

    Gives the id Discord gave each message as soon as it is posted, so the caller can
    record it before the next one: a send that stops halfway then loses nothing.
    """
    webhook = config.DISCORD_WEBHOOK_URL
    if not webhook.startswith(WEBHOOK_PREFIX):
        raise ValueError(
            f"DISCORD_WEBHOOK_URL in .env must start with {WEBHOOK_PREFIX}"
        )
    # Only the part after the fixed Discord address comes from the secret,
    # so the request can go nowhere but Discord.
    path = webhook.removeprefix(WEBHOOK_PREFIX)
    for message in messages:
        body: dict[str, object] = dict(message)
        # A card with no text above it is sent without "content", not with an empty one.
        # If Discord refused an empty field, the digest would stop halfway, stay
        # unmarked as sent, and its first messages would be posted again every hour.
        if not body.get("content"):
            body.pop("content", None)
        # The same flag that hides link previews would hide the cards too.
        if "embeds" not in body:
            body["flags"] = NO_LINK_PREVIEWS
        body["allowed_mentions"] = {
            "parse": []
        }  # text from the web must never ping anyone
        # "?wait=true" makes Discord answer with the message it created, id included.
        with urllib.request.urlopen(
            urllib.request.Request(
                f"https://discord.com/api/webhooks/{path}?wait=true",
                data=json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": config.WEB_USER_AGENT,
                },
            ),
            timeout=config.WEB_TIMEOUT_SECONDS,
        ) as response:
            message_id = int(json.load(response)["id"])
        yield message_id
        time.sleep(config.DISCORD_PAUSE_SECONDS)
