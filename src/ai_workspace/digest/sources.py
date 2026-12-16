"""The digest's news sources: the feeds listed in sources.toml."""

import tomllib
from pathlib import Path

SOURCES_FILE = Path(__file__).with_name("sources.toml")


def load_sources() -> list[dict[str, str]]:
    """Return the news sources listed in sources.toml, each with a name and a url."""
    with SOURCES_FILE.open("rb") as file:
        return tomllib.load(file)["source"]
