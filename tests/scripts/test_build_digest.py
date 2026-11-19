import json
import runpy
from datetime import date
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.digest import compose

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "build_digest.py")


def test_the_script_writes_todays_digest_and_says_where(monkeypatch, tmp_path, capsys):
    def fake_build_digest(database, digest_date):
        database.execute("SELECT 1")  # the script must hand over an open database
        return [{"content": f"# AI news · {digest_date}"}]

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")
    monkeypatch.setattr(compose, "build_digest", fake_build_digest)

    runpy.run_path(SCRIPT, run_name="__main__")

    today = date.today().isoformat()
    written = tmp_path / "digests" / f"{today}.json"
    assert json.loads(written.read_text(encoding="utf-8")) == [
        {"content": f"# AI news · {today}"}
    ]
    assert str(written) in capsys.readouterr().out
