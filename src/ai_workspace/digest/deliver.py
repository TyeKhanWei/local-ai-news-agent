"""The deliver step of the digest: send the day's digest to a Discord channel."""

import json
import time
import urllib.request

from ai_workspace.core import config

WEBHOOK_PREFIX = "https://discord.com/api/webhooks/"
MESSAGE_LIMIT = 2000  # Discord refuses a longer message
NO_LINK_PREVIEWS = 4  # Discord's SUPPRESS_EMBEDS flag: no preview card under each link


def split_for_discord(digest: str, limit: int = MESSAGE_LIMIT) -> list[str]:
    """Split a digest into messages no longer than the limit.

    A title stays with its text, and a source heading stays with its first post.
    """
    units: list[str] = []
    for block in digest.strip().split("\n\n"):
        is_text = not block.startswith(("#", "**["))
        follows_bare_heading = (
            bool(units) and units[-1].startswith("## ") and "\n" not in units[-1]
        )
        if units and (is_text or (block.startswith("**[") and follows_bare_heading)):
            units[-1] += "\n" + block
        else:
            units.append(block)

    messages = [""]
    for unit in (unit[:limit] for unit in units):
        if messages[-1] and len(messages[-1]) + 2 + len(unit) > limit:
            messages.append("")
        messages[-1] = f"{messages[-1]}\n\n{unit}".strip()
    return messages


def send_to_discord(messages: list[str]) -> None:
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
        body = {
            "content": message,
            "flags": NO_LINK_PREVIEWS,
            "allowed_mentions": {
                "parse": []
            },  # text from the web must never ping anyone
        }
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
