"""The rate step: show each top story that has no rating yet and save whether it was useful.

The ratings are the labels for fine-tuning in Phase 4. Each answer is saved at once,
so stopping halfway loses nothing.
"""

import sqlite3
from collections.abc import Callable

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article
from ai_workspace.core.storage.digests import save_rating, unrated_cards
from ai_workspace.digest.compose import card_text

QUESTION = "Useful? y = yes, n = no, s = skip, q = stop: "
ANSWERS = {"y": True, "n": False, "s": None}  # None: no rating, ask again next time
STOP = "q"


def describe_card(article: Article, summary: str | None) -> str:
    """Return the card as plain lines: title, source and date, its text, address."""
    lines = [
        article.title,
        f"{article.source}, {(article.published or 'no date')[:10]}",
    ]
    if text := card_text(article, summary):
        lines.append(text)
    lines.append(article.url)
    return "\n".join(lines)


def rate_cards(database: sqlite3.Connection, ask: Callable[[str], str]) -> int:
    """Show each unrated card and save the answer, until the cards run out or the reader stops.

    Returns how many cards were rated.
    """
    cards = unrated_cards(database, config.MODEL)
    rated = 0
    for number, (article, summary) in enumerate(cards, 1):
        print(f"\n[{number}/{len(cards)}] {describe_card(article, summary)}")
        answer = ask(QUESTION).strip().lower()
        while answer not in ANSWERS and answer != STOP:
            answer = ask(QUESTION).strip().lower()
        if answer == STOP:
            break
        useful = ANSWERS[answer]
        if useful is not None:
            save_rating(database, article.url, useful)
            rated += 1
    return rated
