from contextlib import closing

from ai_workspace.core import storage
from ai_workspace.core.storage import (
    Article,
    articles_between,
    articles_without_chunks,
    articles_without_summary,
    articles_without_topic,
    claim_posts_for_digest,
    load_brief,
    load_chunks,
    open_database,
    rate_digest_message,
    save_brief,
    save_chunks,
    save_digest_message,
    save_new_articles,
    save_summary,
    save_topic,
    topics_for_digest,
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


def test_a_labelled_article_is_no_longer_waiting_for_a_topic_from_that_model(database):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    save_new_articles(database, [old, new])
    since = "2026-11-12T00:00:00+00:00"

    assert articles_without_topic(database, since, model="model-a") == [new]

    save_topic(database, "https://example.com/new", "model-a", "research")

    assert articles_without_topic(database, since, model="model-a") == []
    assert articles_without_topic(database, since, model="model-b") == [new]


def test_recent_posts_are_claimed_for_a_digest_with_their_summaries(database):
    plain = article("https://example.com/plain")
    summarized = article(
        "https://example.com/summarized", published="2026-11-13T09:00:00+00:00"
    )
    save_new_articles(database, [plain, summarized])
    save_summary(database, summarized.url, "model-a", "A short summary.")

    posts = claim_posts_for_digest(
        database, "2026-11-14", since="2026-11-12T00:00:00+00:00", model="model-a"
    )

    assert posts == [(summarized, "A short summary."), (plain, None)]


def test_a_post_goes_into_one_digest_only(database):
    save_new_articles(database, [article("https://example.com/a")])
    since = "2026-11-12T00:00:00+00:00"

    first_day = claim_posts_for_digest(database, "2026-11-14", since, model="model-a")
    next_day = claim_posts_for_digest(database, "2026-11-15", since, model="model-a")
    first_day_again = claim_posts_for_digest(
        database, "2026-11-14", since, model="model-a"
    )

    assert len(first_day) == 1
    assert next_day == []
    assert first_day_again == first_day


def test_posts_older_than_the_given_time_are_not_claimed(database):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    save_new_articles(database, [old])

    posts = claim_posts_for_digest(
        database, "2026-11-14", since="2026-11-12T00:00:00+00:00", model="model-a"
    )

    assert posts == []


def test_a_digest_counts_as_sent_only_after_it_is_marked(database):
    assert not storage.digest_was_sent(database, "2026-11-14")

    storage.mark_digest_sent(database, "2026-11-14")

    assert storage.digest_was_sent(database, "2026-11-14")
    assert not storage.digest_was_sent(database, "2026-11-15")


def test_a_saved_brief_comes_back_for_its_day_and_model_only(database):
    urls = ["https://example.com/b", "https://example.com/a"]
    save_new_articles(database, [article(url) for url in urls])

    save_brief(database, "2026-11-19", "model-a", "The overview.", urls)

    assert load_brief(database, "2026-11-19", "model-a") == ("The overview.", urls)
    assert load_brief(database, "2026-11-19", "model-b") is None
    assert load_brief(database, "2026-11-20", "model-a") is None


def test_the_topics_of_a_days_digest_come_back_by_address(database):
    since = "2026-11-01T00:00:00+00:00"
    save_new_articles(database, [article("https://example.com/a")])
    claim_posts_for_digest(database, "2026-11-19", since, "model-a")
    save_topic(database, "https://example.com/a", "model-a", "research")

    assert topics_for_digest(database, "2026-11-19", "model-a") == {
        "https://example.com/a": "research"
    }
    assert topics_for_digest(database, "2026-11-20", "model-a") == {}


def test_articles_between_two_times_come_newest_first(database):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    new = article("https://example.com/new", published="2026-11-13T00:00:00+00:00")
    newer = article("https://example.com/newer", published="2026-11-14T00:00:00+00:00")
    later = article("https://example.com/later", published="2026-11-20T00:00:00+00:00")
    save_new_articles(database, [old, new, newer, later])

    found = articles_between(
        database, "2026-11-12T00:00:00+00:00", "2026-11-19T00:00:00+00:00"
    )

    assert found == [newer, new]


def test_chunks_are_saved_with_their_vectors_once_per_model(database):
    first, second = article("https://example.com/a"), article("https://example.com/b")
    save_new_articles(database, [first, second])

    save_chunks(
        database, first.url, "model-a", [("One.", [0.5, -1.0]), ("Two.", [2.0, 0.25])]
    )

    assert articles_without_chunks(database, "model-a") == [second]
    assert len(articles_without_chunks(database, "model-b")) == 2
    rows = database.execute(
        "SELECT number, text, vector FROM chunks WHERE url = ? ORDER BY number",
        (first.url,),
    ).fetchall()
    assert [(number, text) for number, text, _ in rows] == [(0, "One."), (1, "Two.")]
    assert storage.vector_from_bytes(rows[1][2]) == [2.0, 0.25]


def test_chunks_are_loaded_with_their_article_up_to_a_time(database):
    early = article("https://example.com/early", published="2026-11-10T00:00:00+00:00")
    late = article("https://example.com/late", published="2026-11-20T00:00:00+00:00")
    save_new_articles(database, [early, late])
    save_chunks(
        database, early.url, "model-a", [("One.", [1.0, 0.0]), ("Two.", [0.0, 1.0])]
    )
    save_chunks(database, late.url, "model-a", [("Later.", [1.0, 1.0])])
    save_chunks(database, early.url, "model-b", [("Other model.", [1.0, 0.0])])

    loaded = load_chunks(database, "model-a", until="2026-11-19T00:00:00+00:00")

    assert [(chunk.article, chunk.number, chunk.text) for chunk in loaded] == [
        (early, 0, "One."),
        (early, 1, "Two."),
    ]
    assert loaded[1].vector == [0.0, 1.0]


def test_a_rating_keeps_only_the_latest_reaction(database):
    save_new_articles(database, [article("https://example.com/a")])
    save_digest_message(database, 1234567890123456789, "https://example.com/a")

    assert rate_digest_message(database, 1234567890123456789, useful=True)
    assert rate_digest_message(database, 1234567890123456789, useful=False)

    rows = database.execute("SELECT url, useful FROM ratings").fetchall()
    assert rows == [("https://example.com/a", 0)]


def test_rating_a_message_that_is_not_a_saved_card_changes_nothing(database):
    save_new_articles(database, [article("https://example.com/a")])
    save_digest_message(database, 1, "https://example.com/a")

    assert not rate_digest_message(database, 2, useful=True)

    assert database.execute("SELECT COUNT(*) FROM ratings").fetchone() == (0,)
