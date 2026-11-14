"""News feeds: which ones to read, how to download one, and how to read the posts in it."""

import http.client
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from ai_workspace.core import config
from ai_workspace.core.storage import Article

SOURCES_FILE = Path(__file__).with_name("sources.toml")
ATOM = "{http://www.w3.org/2005/Atom}"
RSS_FULL_TEXT = "{http://purl.org/rss/1.0/modules/content/}encoded"

# Everything that can go wrong while reading one feed: the network, the server, the XML.
FEED_ERRORS = (OSError, http.client.HTTPException, ET.ParseError)

# This opener speaks HTTPS and nothing else, so no address can make it read a local file.
_https_only = urllib.request.OpenerDirector()
for _handler in (
    urllib.request.HTTPSHandler,
    urllib.request.HTTPRedirectHandler,
    urllib.request.HTTPDefaultErrorHandler,
    urllib.request.HTTPErrorProcessor,
    urllib.request.UnknownHandler,
):
    _https_only.add_handler(_handler())
_https_only.addheaders = [("User-Agent", config.WEB_USER_AGENT)]


def load_sources() -> list[dict[str, str]]:
    """Return the news sources listed in sources.toml, each with a name and a url."""
    with SOURCES_FILE.open("rb") as file:
        return tomllib.load(file)["source"]


def download(url: str) -> bytes:
    """Fetch one feed and return its raw contents."""
    with _https_only.open(url, timeout=config.WEB_TIMEOUT_SECONDS) as response:
        return response.read(config.FEED_MAX_BYTES)


def parse_feed(data: bytes, source: str) -> list[Article]:
    """Turn the XML of an RSS or Atom feed into articles.

    Posts without a web address are left out: there is nothing to open or to tell apart.
    """
    # The bundled XML parser (expat 2.9) rejects the known XML attacks,
    # and download() caps the size of what it is given.
    root = ET.fromstring(data)  # noqa: S314
    if root.tag == f"{ATOM}feed":
        found = [_from_atom(entry, source) for entry in root.iter(f"{ATOM}entry")]
    else:
        found = [_from_rss(item, source) for item in root.iter("item")]
    return [
        article for article in found if article.url.startswith(("https://", "http://"))
    ]


def _from_rss(item: ET.Element, source: str) -> Article:
    return Article(
        source=source,
        url=(item.findtext("link") or "").strip(),
        title=(item.findtext("title") or "").strip(),
        published=_in_utc(item.findtext("pubDate")),
        content=max(
            item.findtext(RSS_FULL_TEXT) or "",
            item.findtext("description") or "",
            key=len,
        ),
    )


def _from_atom(entry: ET.Element, source: str) -> Article:
    links = [
        link
        for link in entry.findall(f"{ATOM}link")
        if link.get("rel", "alternate") == "alternate"
    ]
    texts = [
        "".join(part.itertext())
        for tag in ("content", "summary")
        for part in entry.findall(f"{ATOM}{tag}")
    ]
    return Article(
        source=source,
        url=links[0].get("href", "").strip() if links else "",
        title=(entry.findtext(f"{ATOM}title") or "").strip(),
        published=_in_utc(
            entry.findtext(f"{ATOM}published") or entry.findtext(f"{ATOM}updated")
        ),
        content=max(texts, key=len, default=""),
    )


def _in_utc(text: str | None) -> str | None:
    """Convert a feed's date, in either of the two usual formats, to ISO 8601 in UTC."""
    if not text:
        return None
    try:
        # RSS writes dates like "Fri, 13 Nov 2026 08:30:00 +0800".
        moment = parsedate_to_datetime(text.strip())
    except ValueError:
        try:
            # Atom writes dates like "2026-11-13T00:30:00Z".
            moment = datetime.fromisoformat(text.strip())
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat(timespec="seconds")
