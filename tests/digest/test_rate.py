from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles, save_summary
from ai_workspace.core.storage.digests import save_digest_message
from ai_workspace.digest import rate


def card(number: int) -> Article:
    return Article(
        source="Example",
        url=f"https://example.com/{number}",
        title=f"Story {number}",
        published=f"2026-12-0{number}T08:00:00+00:00",
        content="<p>A short teaser.</p>",
    )


def save_cards(database, count: int) -> list[Article]:
    cards = [card(number) for number in range(1, count + 1)]
    save_new_articles(database, cards)
    for message_id, article in enumerate(cards):
        save_digest_message(database, message_id, article.url)
    return cards


def answers(*replies: str):
    """A fake keyboard: gives the replies in order, and records each question asked."""
    asked = []

    def ask(question: str) -> str:
        asked.append(question)
        return replies[len(asked) - 1]

    return ask, asked


def test_a_card_shows_its_summary_or_else_its_teaser():
    article = card(1)

    assert rate.describe_card(article, "It was big.") == (
        "Story 1\nExample, 2026-12-01\nIt was big.\nhttps://example.com/1"
    )
    assert "A short teaser." in rate.describe_card(article, None)


def test_each_answer_is_saved_skips_wait_and_q_stops(database, capsys):
    save_cards(database, 4)
    save_summary(database, "https://example.com/4", config.MODEL, "Four things.")
    ask, asked = answers("y", "maybe", "N", "s", "q")

    assert rate.rate_cards(database, ask) == 2

    out = capsys.readouterr().out
    assert "[1/4] Story 4" in out  # newest first
    assert "Four things." in out
    assert len(asked) == 5  # "maybe" is asked again
    assert database.execute(
        "SELECT url, useful FROM ratings ORDER BY url"
    ).fetchall() == [
        ("https://example.com/3", 0),
        ("https://example.com/4", 1),
    ]


def test_with_every_card_rated_nothing_is_asked(database):
    ask, asked = answers()

    assert rate.rate_cards(database, ask) == 0
    assert asked == []
