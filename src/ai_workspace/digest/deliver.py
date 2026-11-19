"""The deliver step of the digest: send the day's digest to a Discord channel."""

import json
import time
import urllib.request
from collections.abc import Mapping, Sequence

from ai_workspace.core import config

WEBHOOK_PREFIX = "https://discord.com/api/webhooks/"
NO_LINK_PREVIEWS = 4  # Discord's SUPPRESS_EMBEDS flag: no preview card under each link


def send_to_discord(messages: Sequence[Mapping[str, object]]) -> None:
    """Post the messages, in order, to the Discord channel behind the webhook in .env."""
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
        # The same flag that hides link previews would hide the cards too.
        if "embeds" not in body:
            body["flags"] = NO_LINK_PREVIEWS
        body["allowed_mentions"] = {
            "parse": []
        }  # text from the web must never ping anyone
        urllib.request.urlopen(
            urllib.request.Request(
                f"https://discord.com/api/webhooks/{path}",
                data=json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": config.WEB_USER_AGENT,
                },
            ),
            timeout=config.WEB_TIMEOUT_SECONDS,
        ).close()
        time.sleep(config.DISCORD_PAUSE_SECONDS)
