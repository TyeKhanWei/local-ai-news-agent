import json
import runpy
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.digests import rate_digest_message
from ai_workspace.digest import deliver

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "send_digest.py")


@pytest.fixture
def sent(monkeypatch, tmp_path):
    """Point the script at a temporary folder and collect what it would send to Discord."""
    messages = []
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")

    def send(batch):
        messages.extend(batch)
        return [500 + number for number in range(len(batch))]  # Discord's message ids

    monkeypatch.setattr(deliver, "send_to_discord", send)
    return messages


def write_todays_digest(tmp_path, card_url: str | None = None) -> None:
    folder = tmp_path / "digests"
    folder.mkdir()
    digest = folder / f"{date.today().isoformat()}.json"
    messages: list[dict] = [{"content": "# AI news"}]
    if card_url:
        messages.append({"content": "", "embeds": [{"url": card_url}]})
    digest.write_text(json.dumps(messages), encoding="utf-8")


def test_todays_digest_is_sent_only_once(sent, tmp_path, capsys):
    write_todays_digest(tmp_path)

    runpy.run_path(SCRIPT, run_name="__main__")
    runpy.run_path(SCRIPT, run_name="__main__")

    assert sent == [{"content": "# AI news"}]
    assert "already sent" in capsys.readouterr().out


def test_without_a_digest_for_today_nothing_is_sent(sent):
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(SCRIPT, run_name="__main__")

    assert "build_digest.py" in str(stop.value)
    assert sent == []


@pytest.mark.usefixtures("sent")
def test_each_card_message_is_remembered_so_a_reaction_can_rate_its_article(tmp_path):
    url = "https://example.com/a"
    with closing(open_database(tmp_path / "news.db")) as database:
        save_new_articles(database, [Article("Example", url, "A", None, "text")])
    write_todays_digest(tmp_path, card_url=url)

    runpy.run_path(SCRIPT, run_name="__main__")

    with closing(open_database(tmp_path / "news.db")) as database:
        assert database.execute("SELECT * FROM digest_messages").fetchall() == [
            (501, url)  # the card was the second message; the overview is not rateable
        ]
        assert rate_digest_message(database, 501, useful=True)
        assert not rate_digest_message(database, 500, useful=True)
