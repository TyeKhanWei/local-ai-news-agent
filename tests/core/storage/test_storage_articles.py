from ai_workspace.core.storage.articles import (
    articles_between,
    articles_without_summary,
    articles_without_topic,
    save_new_articles,
    save_summary,
    save_topic,
    topics_by_model,
)


def test_saving_returns_how_many_articles_were_new(database, article):
    new = save_new_articles(
        database, [article("https://example.com/a"), article("https://example.com/b")]
    )

    assert new == 2


def test_an_article_already_saved_is_skipped(database, article):
    save_new_articles(database, [article("https://example.com/a")])

    new = save_new_articles(
        database, [article("https://example.com/a"), article("https://example.com/c")]
    )

    assert new == 1


def test_only_articles_published_since_the_given_time_are_waiting(database, article):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    save_new_articles(database, [old, new])

    waiting = articles_without_summary(
        database, since="2026-11-12T00:00:00+00:00", model="model-a"
    )

    assert waiting == [new]


def test_a_summarized_article_is_no_longer_waiting_for_that_model(database, article):
    save_new_articles(database, [article("https://example.com/a")])
    since = "2026-11-01T00:00:00+00:00"

    save_summary(database, "https://example.com/a", "model-a", "A short summary.")

    assert articles_without_summary(database, since, model="model-a") == []
    assert len(articles_without_summary(database, since, model="model-b")) == 1


def test_a_labelled_article_is_no_longer_waiting_for_a_topic_from_that_model(
    database, article
):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    save_new_articles(database, [old, new])
    since = "2026-11-12T00:00:00+00:00"

    assert articles_without_topic(database, since, model="model-a") == [new]

    save_topic(database, "https://example.com/new", "model-a", "research")

    assert articles_without_topic(database, since, model="model-a") == []
    assert articles_without_topic(database, since, model="model-b") == [new]


def test_articles_between_two_times_come_newest_first(database, article):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    newer = article("https://example.com/newer", published="2026-11-14T00:00:00+00:00")
    later = article("https://example.com/later", published="2026-11-20T00:00:00+00:00")
    save_new_articles(database, [old, new, newer, later])

    found = articles_between(
        database, "2026-11-12T00:00:00+00:00", "2026-11-19T00:00:00+00:00"
    )

    assert found == [newer, new]


def test_each_models_topics_come_back_by_address(database, article):
    save_new_articles(database, [article("https://example.com/a")])
    save_topic(database, "https://example.com/a", "teacher", "models")
    save_topic(database, "https://example.com/a", "student", "tools")

    assert topics_by_model(database, "teacher") == {"https://example.com/a": "models"}
    assert topics_by_model(database, "nobody") == {}
