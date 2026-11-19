import io
import json

import pytest

from ai_workspace.core import config
from ai_workspace.digest import deliver


def test_each_message_is_posted_to_the_webhook(monkeypatch):
    posted = []

    def fake_urlopen(request, timeout):
        posted.append((request.full_url, json.loads(request.data), timeout))
        return io.BytesIO(b"")  # Discord answers with an empty "204 No Content"

    webhook = "https://discord.com/api/webhooks/123/not-a-real-token"
    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", webhook)
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    deliver.send_to_discord([{"content": "first"}, {"content": "second"}])

    assert [body["content"] for _, body, _ in posted] == ["first", "second"]
    assert {address for address, _, _ in posted} == {webhook}
    assert all(timeout == config.WEB_TIMEOUT_SECONDS for _, _, timeout in posted)


def test_messages_cannot_ping_anyone_and_only_cards_show_embeds(monkeypatch):
    bodies = []

    def fake_urlopen(request, timeout):
        bodies.append((json.loads(request.data), timeout))
        return io.BytesIO(b"")

    monkeypatch.setattr(
        config, "DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/x"
    )
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    deliver.send_to_discord(
        [
            {"content": "@everyone look at https://example.com"},
            {"content": "@here", "embeds": [{"title": "A card"}]},
            {"content": "x", "allowed_mentions": {"parse": ["everyone"]}},
        ]
    )

    text, cards, sneaky = (body for body, _ in bodies)
    assert all(
        body["allowed_mentions"] == {"parse": []} for body in (text, cards, sneaky)
    )
    assert text["flags"] == 4  # no preview card under each link
    assert "flags" not in cards  # the same flag would hide the cards themselves
    assert cards["embeds"] == [{"title": "A card"}]


@pytest.mark.parametrize("address", ["", "https://example.com/api/webhooks/123/token"])
def test_an_address_that_is_not_a_discord_webhook_is_refused(monkeypatch, address):
    def no_request_allowed(request, timeout):
        pytest.fail(f"a request was made to {request.full_url} (timeout {timeout})")

    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", address)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", no_request_allowed)

    with pytest.raises(ValueError, match="DISCORD_WEBHOOK_URL"):
        deliver.send_to_discord([{"content": "first"}])
