from ai_workspace.core.storage.articles import (
    save_new_articles,
    save_summary,
    save_topic,
)
from ai_workspace.core.storage.digests import (
    claim_posts_for_digest,
    digest_was_sent,
    load_brief,
    mark_digest_sent,
    posted_count,
    rate_digest_message,
    rating_counts,
    save_brief,
    save_digest_message,
    save_posted_message,
    save_rating,
    topics_for_digest,
    unrated_cards,
)


def test_recent_posts_are_claimed_for_a_digest_with_their_summaries(database, article):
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


def test_a_post_goes_into_one_digest_only(database, article):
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


def test_posts_older_than_the_given_time_are_not_claimed(database, article):
    old = article("https://example.com/old", published="2026-11-01T00:00:00+00:00")
    save_new_articles(database, [old])

    posts = claim_posts_for_digest(
        database, "2026-11-14", since="2026-11-12T00:00:00+00:00", model="model-a"
    )

    assert posts == []


def test_a_digest_counts_as_sent_only_after_it_is_marked(database):
    assert not digest_was_sent(database, "2026-11-14")

    mark_digest_sent(database, "2026-11-14")

    assert digest_was_sent(database, "2026-11-14")
    assert not digest_was_sent(database, "2026-11-15")


def test_a_saved_brief_comes_back_for_its_day_and_model_only(database, article):
    urls = ["https://example.com/b", "https://example.com/a"]
    save_new_articles(database, [article(url) for url in urls])

    save_brief(database, "2026-11-19", "model-a", "The overview.", urls)

    assert load_brief(database, "2026-11-19", "model-a") == ("The overview.", urls)
    assert load_brief(database, "2026-11-19", "model-b") is None
    assert load_brief(database, "2026-11-20", "model-a") is None


def test_the_topics_of_a_days_digest_come_back_by_address(database, article):
    since = "2026-11-01T00:00:00+00:00"
    save_new_articles(database, [article("https://example.com/a")])
    claim_posts_for_digest(database, "2026-11-19", since, "model-a")
    save_topic(database, "https://example.com/a", "model-a", "research")

    assert topics_for_digest(database, "2026-11-19", "model-a") == {
        "https://example.com/a": "research"
    }
    assert topics_for_digest(database, "2026-11-20", "model-a") == {}


def test_a_rating_keeps_only_the_latest_reaction(database, article):
    save_new_articles(database, [article("https://example.com/a")])
    save_digest_message(database, 1234567890123456789, "https://example.com/a")

    assert rate_digest_message(database, 1234567890123456789, useful=True)
    assert rate_digest_message(database, 1234567890123456789, useful=False)

    rows = database.execute("SELECT url, useful FROM ratings").fetchall()
    assert rows == [("https://example.com/a", 0)]


def test_rating_a_message_that_is_not_a_saved_card_changes_nothing(database, article):
    save_new_articles(database, [article("https://example.com/a")])
    save_digest_message(database, 1, "https://example.com/a")

    assert not rate_digest_message(database, 2, useful=True)

    assert database.execute("SELECT COUNT(*) FROM ratings").fetchone() == (0,)


def test_posted_messages_are_counted_per_day(database):
    assert posted_count(database, "2026-11-30") == 0

    save_posted_message(database, "2026-11-30", 0, 500)
    save_posted_message(database, "2026-11-30", 1, 501)

    assert posted_count(database, "2026-11-30") == 2
    assert posted_count(database, "2026-12-01") == 0


def test_a_rating_saved_by_address_also_keeps_only_the_latest(database, article):
    save_new_articles(database, [article("https://example.com/a")])

    save_rating(database, "https://example.com/a", useful=False)
    save_rating(database, "https://example.com/a", useful=True)

    rows = database.execute("SELECT url, useful FROM ratings").fetchall()
    assert rows == [("https://example.com/a", 1)]


def test_only_cards_without_a_rating_wait_newest_first_with_their_summary(
    database, article
):
    old = article("https://example.com/old", "2026-12-01T08:00:00+00:00")
    new = article("https://example.com/new", "2026-12-02T08:00:00+00:00")
    rated = article("https://example.com/rated", "2026-12-03T08:00:00+00:00")
    not_a_card = article("https://example.com/list", "2026-12-04T08:00:00+00:00")
    save_new_articles(database, [old, new, rated, not_a_card])
    for message_id, card in enumerate([old, new, rated, new]):  # new was resent
        save_digest_message(database, message_id, card.url)
    save_summary(database, new.url, "a model", "New things happened.")
    save_rating(database, rated.url, useful=True)

    assert unrated_cards(database, "a model") == [
        (new, "New things happened."),
        (old, None),
    ]


def test_ratings_are_counted_as_useful_and_not_useful(database, article):
    assert rating_counts(database) == (0, 0)
    save_new_articles(database, [article(f"https://example.com/{n}") for n in "abc"])
    for url, useful in [("a", True), ("b", True), ("c", False)]:
        save_rating(database, f"https://example.com/{url}", useful)

    assert rating_counts(database) == (2, 1)
