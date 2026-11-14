import io

import pytest

from ai_workspace.core import config
from ai_workspace.core.storage import Article
from ai_workspace.digest import feeds

RSS = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Example</title>
    <item>
      <title>First post</title>
      <link>https://example.com/first</link>
      <pubDate>Fri, 13 Nov 2026 08:30:00 +0800</pubDate>
      <description>A short teaser</description>
      <content:encoded><![CDATA[<p>The full text of the first post.</p>]]></content:encoded>
    </item>
    <item>
      <title>No address</title>
      <description>Nothing to open</description>
    </item>
    <item>
      <title>Not a web address</title>
      <link>javascript:alert(1)</link>
    </item>
    <item>
      <title>No date</title>
      <link>https://example.com/undated</link>
      <description>Text only</description>
    </item>
  </channel>
</rss>"""

ATOM = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Example</title>
  <entry>
    <title>An entry</title>
    <link rel="self" href="https://example.com/feed/1"/>
    <link rel="alternate" href="https://example.com/entry"/>
    <published>2026-11-13T00:30:00Z</published>
    <summary>Short</summary>
    <content type="html">&lt;p&gt;The longer text of the entry.&lt;/p&gt;</content>
  </entry>
</feed>"""


def test_an_rss_item_becomes_an_article():
    first = feeds.parse_feed(RSS, "Example")[0]

    assert first == Article(
        source="Example",
        url="https://example.com/first",
        title="First post",
        published="2026-11-13T00:30:00+00:00",
        content="<p>The full text of the first post.</p>",
    )


def test_items_without_a_web_address_are_left_out():
    titles = [article.title for article in feeds.parse_feed(RSS, "Example")]

    assert titles == ["First post", "No date"]


def test_an_item_without_a_date_has_none():
    undated = feeds.parse_feed(RSS, "Example")[1]

    assert undated.published is None


def test_an_atom_entry_becomes_an_article():
    assert feeds.parse_feed(ATOM, "Example") == [
        Article(
            source="Example",
            url="https://example.com/entry",
            title="An entry",
            published="2026-11-13T00:30:00+00:00",
            content="<p>The longer text of the entry.</p>",
        )
    ]


@pytest.mark.parametrize("address", ["file:///etc/hosts", "http://example.com/feed"])
def test_download_refuses_anything_but_https(address):
    with pytest.raises(OSError, match="unknown url type"):
        feeds.download(address)


def test_download_uses_the_timeout_and_the_size_limit(monkeypatch):
    opened = []

    def fake_open(url, timeout):
        opened.append((url, timeout))
        return io.BytesIO(b"x" * 50)

    monkeypatch.setattr(config, "FEED_MAX_BYTES", 10)
    monkeypatch.setattr(feeds._https_only, "open", fake_open)

    assert feeds.download("https://example.com/feed") == b"x" * 10
    assert opened == [("https://example.com/feed", config.FEED_TIMEOUT_SECONDS)]


def test_every_source_has_a_name_and_an_https_address():
    sources = feeds.load_sources()

    assert sources
    for source in sources:
        assert set(source) == {"name", "url"}
        assert source["url"].startswith("https://")


def test_source_names_are_unique():
    names = [source["name"] for source in feeds.load_sources()]

    assert len(names) == len(set(names))
