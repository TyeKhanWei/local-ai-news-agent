from contextlib import closing

from ai_workspace.core.storage import Article, open_database, save_new_articles


def article(url: str) -> Article:
    return Article(
        source="Example",
        url=url,
        title="A title",
        published="2026-11-13T08:00:00+00:00",
        content="Some text",
    )


def test_saving_returns_how_many_articles_were_new(database):
    new = save_new_articles(
        database, [article("https://example.com/a"), article("https://example.com/b")]
    )

    assert new == 2


def test_an_article_already_saved_is_skipped(database):
    save_new_articles(database, [article("https://example.com/a")])

    new = save_new_articles(
        database, [article("https://example.com/a"), article("https://example.com/c")]
    )

    assert new == 1


def test_saved_articles_are_still_there_after_reopening(tmp_path):
    path = tmp_path / "news.db"
    with closing(open_database(path)) as database:
        save_new_articles(database, [article("https://example.com/a")])

    with closing(open_database(path)) as database:
        assert save_new_articles(database, [article("https://example.com/a")]) == 0
