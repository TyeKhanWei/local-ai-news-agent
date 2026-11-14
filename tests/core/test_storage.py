from contextlib import closing

from ai_workspace.core.storage import (
    Article,
    articles_without_summary,
    open_database,
    save_new_articles,
    save_summary,
)


def article(url: str, published: str = "2026-11-13T08:00:00+00:00") -> Article:
    return Article(
        source="Example",
        url=url,
        title="A title",
        published=published,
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


def test_only_articles_published_since_the_given_time_are_waiting(database):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    save_new_articles(database, [old, new])

    waiting = articles_without_summary(
        database, since="2026-11-12T00:00:00+00:00", model="model-a"
    )

    assert waiting == [new]


def test_a_summarized_article_is_no_longer_waiting_for_that_model(database):
    save_new_articles(database, [article("https://example.com/a")])
    since = "2026-11-01T00:00:00+00:00"

    save_summary(database, "https://example.com/a", "model-a", "A short summary.")

    assert articles_without_summary(database, since, model="model-a") == []
    assert len(articles_without_summary(database, since, model="model-b")) == 1
