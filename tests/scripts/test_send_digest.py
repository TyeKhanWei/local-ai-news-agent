import json
import runpy
from datetime import date
from pathlib import Path

import pytest

from ai_workspace.core import config
from ai_workspace.digest import deliver

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "send_digest.py")


@pytest.fixture
def sent(monkeypatch, tmp_path):
    """Point the script at a temporary folder and collect what it would send to Discord."""
    messages = []
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")
    monkeypatch.setattr(deliver, "send_to_discord", messages.extend)
    return messages


def write_todays_digest(tmp_path) -> None:
    folder = tmp_path / "digests"
    folder.mkdir()
    digest = folder / f"{date.today().isoformat()}.json"
    digest.write_text(json.dumps([{"content": "# AI news"}]), encoding="utf-8")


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
