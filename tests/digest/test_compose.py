from datetime import UTC, datetime, timedelta

from ai_workspace.core import config
from ai_workspace.core.storage import Article, save_new_articles, save_summary
from ai_workspace.digest import compose

LONG_TEXT = "<p>" + "Long text. " * 100 + "</p>"


def post(
    source: str = "Example",
    url: str = "https://example.com/a",
    title: str = "A title",
    content: str = "",
) -> Article:
    return Article(source, url, title, "2026-11-13T08:00:00+00:00", content)


def render(posts, source_order=("Example",)) -> str:
    return compose.render_digest("2026-11-14", posts, list(source_order), "model-a")


def test_a_post_with_a_summary_shows_it_under_the_linked_title():
    digest = render([(post(content=LONG_TEXT), "The model's summary.")])

    assert (
        "## Example\n\n**[A title](<https://example.com/a>)**\n\nThe model's summary.\n"
        in digest
    )


def test_a_short_post_without_a_summary_shows_its_own_text():
    digest = render([(post(content="<p>The publisher's teaser.</p>"), None)])

    assert (
        "**[A title](<https://example.com/a>)**\n\nThe publisher's teaser.\n" in digest
    )


def test_a_long_post_without_a_summary_shows_only_its_title():
    digest = render([(post(content=LONG_TEXT), None)])

    assert "**[A title](<https://example.com/a>)**" in digest
    assert "Long text." not in digest


def test_sources_follow_the_given_order_and_others_go_last():
    posts = [
        (post(source="Gone", url="https://example.com/1"), None),
        (post(source="Second", url="https://example.com/2"), None),
        (post(source="First", url="https://example.com/3"), None),
    ]

    digest = render(posts, source_order=("First", "Second"))

    headings = [line for line in digest.splitlines() if line.startswith("## ")]
    assert headings == ["## First", "## Second", "## Gone"]


def test_the_top_of_the_digest_gives_the_date_the_counts_and_the_model():
    posts = [
        (post(url="https://example.com/1"), None),
        (post(url="https://example.com/2"), None),
    ]

    digest = render(posts)

    assert digest.startswith("# AI news digest: 2026-11-14\n")
    assert "Posts: 2. Sources: 1." in digest
    assert "model-a" in digest


def test_square_brackets_in_a_title_become_round_so_the_link_survives():
    digest = render([(post(title="[News] A title"), None)])

    assert "**[(News) A title](<https://example.com/a>)**" in digest


def test_a_post_without_a_title_is_shown_by_its_address():
    digest = render([(post(title=""), None)])

    assert "**[https://example.com/a](<https://example.com/a>)**" in digest


def test_a_post_appears_in_one_days_digest_only(database):
    an_hour_ago = datetime.now(UTC) - timedelta(hours=1)
    article = Article(
        source="Example",
        url="https://example.com/a",
        title="A title",
        published=an_hour_ago.isoformat(timespec="seconds"),
        content=LONG_TEXT,
    )
    save_new_articles(database, [article])
    save_summary(database, article.url, config.MODEL, "The model's summary.")

    today = compose.build_digest(database, "2026-11-14")
    today_again = compose.build_digest(database, "2026-11-14")
    tomorrow = compose.build_digest(database, "2026-11-15")

    assert "The model's summary." in today
    assert today_again == today
    assert "Posts: 0." in tomorrow
