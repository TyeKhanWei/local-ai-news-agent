import json
import runpy
from contextlib import closing
from pathlib import Path

from ai_workspace.core import config, llm, web
from ai_workspace.core.storage.database import open_database
from ai_workspace.core.storage.stocks import Headline, save_headlines
from ai_workspace.stocks import report, sentiment

SCRIPTS = Path(__file__).parents[2] / "scripts"
CHART = {
    "chart": {
        "result": [
            {
                "meta": {"gmtoffset": 0},
                "timestamp": [1797300000 + n * 86400 for n in range(30)],
                "indicators": {"quote": [{"close": [100.0 + n for n in range(30)]}]},
            }
        ]
    }
}
FEED = b"""<rss version="2.0"><channel><item><title>Nvidia news</title>
<link>https://e.com/a</link></item></channel></rss>"""


def test_prices_news_and_report_run_in_a_row(monkeypatch, tmp_path, capsys):
    def fake_download(url):
        return json.dumps(CHART).encode() if "finance" in url else FEED

    unloaded = []
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "WATCHLIST", {"NVDA": "Nvidia"})
    monkeypatch.setattr(web, "download", fake_download)

    def no_model_call(
        prompt,
    ):  # the headline has no date, so there is no news this week
        raise AssertionError(f"the model was called with: {prompt[:40]}")

    monkeypatch.setattr(report, "chat", no_model_call)
    monkeypatch.setattr(llm, "unload", lambda model=None: unloaded.append(model))
    monkeypatch.setattr(sentiment, "embed", lambda texts: [[1.0, 0.0] for _ in texts])

    for script in ("fetch_prices.py", "fetch_stock_news.py", "stock_report.py"):
        runpy.run_path(str(SCRIPTS / script), run_name="__main__")

    out = capsys.readouterr().out
    assert "NVDA      129.00 on 2027-01-13  day +0.8%  month +19.4%  0.0% below" in out
    assert "NVDA      1 found    1 new" in out
    [saved] = (tmp_path / "reports").glob("*-stocks.md")
    assert "| Nvidia (NVDA) | 129.00 |" in saved.read_text(encoding="utf-8")
    assert unloaded == [config.EMBED_MODEL, None]  # the embedder, then the chat model


def test_the_sentiment_model_is_trained_and_scored_on_test_headlines(
    monkeypatch, tmp_path, capsys
):
    with closing(open_database(tmp_path / "news.db")) as database:
        save_headlines(
            database,
            [
                Headline(
                    "NVDA", f"https://e.com/{word}{n}", f"{word} {n}", "2026-12-15"
                )
                for word in ("up", "down")
                for n in range(4)
            ],
        )
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "EVALS_DIR", tmp_path)
    monkeypatch.setattr(llm, "unload", lambda _model=None: None)
    monkeypatch.setattr(
        sentiment,
        "chat",
        lambda prompt, _model: "positive" if "up" in prompt else "negative",
    )
    monkeypatch.setattr(
        sentiment,
        "embed",
        lambda texts: [[1.0, 0.0] if "up" in t else [0.0, 1.0] for t in texts],
    )
    monkeypatch.setattr(
        sentiment, "part_of", lambda url: "test" if url.endswith("0") else "train"
    )

    runpy.run_path(str(SCRIPTS / "train_sentiment.py"), run_name="__main__")

    out = capsys.readouterr().out
    assert "New teacher labels: 8. New embeddings: 8." in out
    assert "Agrees with the teacher on 2 of 2 test headlines (100%)." in out
    [saved] = (tmp_path / "results").glob("*-sentiment.json")
    assert json.loads(saved.read_text())["agrees"] == "2/2"
