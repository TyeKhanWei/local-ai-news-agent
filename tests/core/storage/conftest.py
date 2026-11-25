"""What every storage test needs: a way to make an article."""

import pytest

from ai_workspace.core.storage.articles import Article


@pytest.fixture
def article():
    """Make an article with the given address; the other fields do not matter here."""

    def make(url: str, published: str = "2026-11-13T08:00:00+00:00") -> Article:
        return Article(
            source="Example",
            url=url,
            title="A title",
            published=published,
            content="Some text",
        )

    return make
