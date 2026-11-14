import io
import json

import pytest

from ai_workspace.core import config
from ai_workspace.digest import deliver

DIGEST = """# AI news digest: 2026-11-14

Posts: 3. Sources: 2.

## First source

**[Title one](<https://example.com/1>)**

Text one.

**[Title two](<https://example.com/2>)**

## Second source

**[Title three](<https://example.com/3>)**

Text three.
"""


def test_a_short_digest_is_one_message():
    messages = deliver.split_for_discord(DIGEST)

    assert len(messages) == 1
    assert "Title one" in messages[0]
    assert "Text three." in messages[0]


def test_a_long_digest_is_split_into_messages_within_the_limit():
    messages = deliver.split_for_discord(DIGEST, limit=120)

    assert len(messages) > 1
    assert all(len(message) <= 120 for message in messages)


def test_splitting_keeps_a_title_with_its_text_and_a_heading_with_its_first_post():
    messages = deliver.split_for_discord(DIGEST, limit=120)

    with_title_one = next(message for message in messages if "Title one" in message)
    with_title_three = next(message for message in messages if "Title three" in message)
    assert "## First source" in with_title_one
    assert "Text one." in with_title_one
    assert "## Second source" in with_title_three
    assert "Text three." in with_title_three


def test_splitting_loses_nothing_and_repeats_nothing():
    messages = deliver.split_for_discord(DIGEST, limit=120)

    for piece in (
        "Posts: 3.",
        "Title one",
        "Text one.",
        "Title two",
        "Title three",
        "Text three.",
    ):
        assert sum(piece in message for message in messages) == 1


def test_each_message_is_posted_to_the_webhook(monkeypatch):
    posted = []

    def fake_urlopen(request, timeout):
        posted.append((request.full_url, json.loads(request.data), timeout))
        return io.BytesIO(b"")  # Discord answers with an empty "204 No Content"

    webhook = "https://discord.com/api/webhooks/123/not-a-real-token"
    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", webhook)
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    deliver.send_to_discord(["first", "second"])

    assert [body["content"] for _, body, _ in posted] == ["first", "second"]
    assert {address for address, _, _ in posted} == {webhook}
    assert all(timeout == config.WEB_TIMEOUT_SECONDS for _, _, timeout in posted)


def test_messages_cannot_ping_anyone_or_show_link_previews(monkeypatch):
    bodies = []

    def fake_urlopen(request, timeout):
        bodies.append((json.loads(request.data), timeout))
        return io.BytesIO(b"")

    monkeypatch.setattr(
        config, "DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/x"
    )
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    deliver.send_to_discord(["@everyone look at https://example.com"])

    body = bodies[0][0]
    assert body["allowed_mentions"] == {"parse": []}
    assert body["flags"] == 4


@pytest.mark.parametrize("address", ["", "https://example.com/api/webhooks/123/token"])
def test_an_address_that_is_not_a_discord_webhook_is_refused(monkeypatch, address):
    def no_request_allowed(request, timeout):
        pytest.fail(f"a request was made to {request.full_url} (timeout {timeout})")

    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", address)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", no_request_allowed)

    with pytest.raises(ValueError, match="DISCORD_WEBHOOK_URL"):
        deliver.send_to_discord(["first"])
