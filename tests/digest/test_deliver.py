import io
import json

import pytest

from ai_workspace.core import config
from ai_workspace.digest import deliver


def discord_answer(number: int) -> io.BytesIO:
    """What Discord sends back for a message posted with ?wait=true: the message, id first."""
    return io.BytesIO(json.dumps({"id": str(number)}).encode())


def test_each_message_is_posted_to_the_webhook_and_its_id_returned(monkeypatch):
    posted = []

    def fake_urlopen(request, timeout):
        posted.append((request.full_url, json.loads(request.data), timeout))
        return discord_answer(1000 + len(posted))

    webhook = "https://discord.com/api/webhooks/123/not-a-real-token"
    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", webhook)
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    ids = list(deliver.send_to_discord([{"content": "first"}, {"content": "second"}]))

    assert ids == [1001, 1002]  # Discord's ids are text; the caller gets numbers
    assert [body["content"] for _, body, _ in posted] == ["first", "second"]
    assert {address for address, _, _ in posted} == {webhook + "?wait=true"}
    assert all(timeout == config.WEB_TIMEOUT_SECONDS for _, _, timeout in posted)


def test_messages_cannot_ping_anyone_and_only_cards_show_embeds(monkeypatch):
    bodies = []

    def fake_urlopen(request, timeout):
        bodies.append((json.loads(request.data), timeout))
        return discord_answer(len(bodies))

    monkeypatch.setattr(
        config, "DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/x"
    )
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    list(
        deliver.send_to_discord(
            [
                {"content": "@everyone look at https://example.com"},
                {"content": "@here", "embeds": [{"title": "A card"}]},
                {"content": "x", "allowed_mentions": {"parse": ["everyone"]}},
            ]
        )
    )

    text, cards, sneaky = (body for body, _ in bodies)
    assert all(
        body["allowed_mentions"] == {"parse": []} for body in (text, cards, sneaky)
    )
    assert text["flags"] == 4  # no preview card under each link
    assert "flags" not in cards  # the same flag would hide the cards themselves
    assert cards["embeds"] == [{"title": "A card"}]


def test_a_card_with_no_text_is_sent_without_an_empty_content_field(monkeypatch):
    bodies = []

    def fake_urlopen(request, **_):  # the timeout is checked in the first test
        bodies.append(json.loads(request.data))
        return discord_answer(len(bodies))

    monkeypatch.setattr(
        config, "DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/x"
    )
    monkeypatch.setattr(config, "DISCORD_PAUSE_SECONDS", 0)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", fake_urlopen)

    list(
        deliver.send_to_discord(
            [
                {"content": "## 🔥 Top stories", "embeds": [{"title": "First"}]},
                {"content": "", "embeds": [{"title": "Second"}]},
            ]
        )
    )

    with_heading, without = bodies
    assert with_heading["content"] == "## 🔥 Top stories"
    assert "content" not in without
    assert without["embeds"] == [{"title": "Second"}]


@pytest.mark.parametrize("address", ["", "https://example.com/api/webhooks/123/token"])
def test_an_address_that_is_not_a_discord_webhook_is_refused(monkeypatch, address):
    def no_request_allowed(request, timeout):
        pytest.fail(f"a request was made to {request.full_url} (timeout {timeout})")

    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", address)
    monkeypatch.setattr(deliver.urllib.request, "urlopen", no_request_allowed)

    with pytest.raises(ValueError, match="DISCORD_WEBHOOK_URL"):
        list(deliver.send_to_discord([{"content": "first"}]))
