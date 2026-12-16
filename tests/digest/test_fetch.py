from ai_workspace.core import web
from ai_workspace.digest import sources
from ai_workspace.digest.fetch import SourceResult, fetch_news

FEED = b"""<rss version="2.0"><channel>
<item><title>A post</title><link>https://up.example/post</link></item>
</channel></rss>"""


def use_two_sources(monkeypatch):
    """Replace the real source list and the network: one source is down, one is up."""
    listed = [
        {"name": "Down", "url": "https://down.example/feed"},
        {"name": "Up", "url": "https://up.example/feed"},
    ]

    def fake_download(url):
        if "down" in url:
            raise TimeoutError("timed out")
        return FEED

    monkeypatch.setattr(sources, "load_sources", lambda: listed)
    monkeypatch.setattr(web, "download", fake_download)


def test_a_failing_source_is_reported_and_the_rest_carry_on(monkeypatch, database):
    use_two_sources(monkeypatch)

    assert fetch_news(database) == [
        SourceResult("Down", error="TimeoutError: timed out"),
        SourceResult("Up", found=1, new=1),
    ]


def test_a_second_run_finds_the_same_posts_but_saves_none(monkeypatch, database):
    use_two_sources(monkeypatch)
    fetch_news(database)

    assert fetch_news(database)[1] == SourceResult("Up", found=1, new=0)
