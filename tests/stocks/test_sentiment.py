import pytest

from ai_workspace.core import config
from ai_workspace.core.storage.stocks import (
    Headline,
    headline_vectors,
    save_headline_vectors,
    save_headlines,
    save_sentiment,
    sentiments_by_model,
)
from ai_workspace.stocks import sentiment

UP = Headline(
    "NVDA", "https://e.com/up", "Nvidia beats forecasts", "2026-12-15T08:00:00+00:00"
)
DOWN = Headline(
    "NVDA", "https://e.com/down", "Nvidia shares fall", "2026-12-15T09:00:00+00:00"
)


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("positive", "positive"),
        ("**Negative**.", "negative"),
        (" neutral\n", "neutral"),
        ("buy now", "unclear"),
        ("", "unclear"),
    ],
)
def test_the_reply_becomes_one_known_sentiment_or_unclear(reply, expected):
    assert sentiment.sentiment_from_reply(reply) == expected


def test_each_headline_is_judged_once_by_the_named_model(monkeypatch, database):
    asked = []

    def fake_chat(prompt, model):
        asked.append((model, prompt))
        return "positive" if "beats" in prompt else "negative"

    monkeypatch.setattr(sentiment, "chat", fake_chat)
    save_headlines(database, [UP, DOWN])

    first = list(sentiment.label_headlines(database, "teacher"))
    second = list(sentiment.label_headlines(database, "teacher"))

    assert first == [(UP, "positive"), (DOWN, "negative")]
    assert second == []
    assert {model for model, _ in asked} == {"teacher"}
    assert "for Nvidia's shareholders" in asked[0][1]
    assert sentiments_by_model(database, "teacher")[(DOWN.url, "NVDA")] == "negative"


def test_headlines_are_embedded_in_batches_and_only_once(monkeypatch, database):
    batches = []

    def fake_embed(texts):
        batches.append(texts)
        return [[float(len(text)), 1.0] for text in texts]

    monkeypatch.setattr(sentiment, "embed", fake_embed)
    monkeypatch.setattr(sentiment, "EMBED_BATCH", 1)
    save_headlines(database, [UP, DOWN])

    assert sentiment.embed_headlines(database) == 2
    assert sentiment.embed_headlines(database) == 0
    assert batches == [["Nvidia beats forecasts"], ["Nvidia shares fall"]]
    assert headline_vectors(database, config.EMBED_MODEL)[(UP.url, "NVDA")] == [
        22.0,
        1.0,
    ]


def test_the_model_is_an_average_per_sentiment_and_picks_the_closest():
    examples = [
        ([1.0, 0.0], "positive"),
        ([0.8, 0.2], "positive"),
        ([0.0, 1.0], "negative"),
        ([5.0, 5.0], "unclear"),
    ]

    centroids = sentiment.train(examples)

    assert centroids == {"positive": [0.9, 0.1], "negative": [0.0, 1.0]}
    assert sentiment.predict(centroids, [0.7, 0.1]) == "positive"
    assert sentiment.predict(centroids, [0.1, 0.9]) == "negative"


def test_the_teachers_examples_are_split_and_unclear_ones_left_out(
    monkeypatch, database
):
    monkeypatch.setattr(
        sentiment, "part_of", lambda url: "test" if "down" in url else "valid"
    )
    odd = Headline("NVDA", "https://e.com/odd", "Odd", "2026-12-15T10:00:00+00:00")
    save_headlines(database, [UP, DOWN, odd])
    for headline, said in ((UP, "positive"), (DOWN, "negative"), (odd, "unclear")):
        save_sentiment(database, headline, config.TEACHER_MODEL, said)
    save_headline_vectors(
        database,
        config.EMBED_MODEL,
        [(UP, [1.0, 0.0]), (DOWN, [0.0, 1.0]), (odd, [1.0, 1.0])],
    )

    parts = sentiment.teacher_examples(database)

    assert parts == {
        "train": [([1.0, 0.0], "positive")],
        "test": [([0.0, 1.0], "negative")],
    }


def test_evaluation_counts_right_answers_per_sentiment_and_mood_counts_all():
    centroids = {"positive": [1.0, 0.0], "negative": [0.0, 1.0]}
    examples = [
        ([0.9, 0.1], "positive"),
        ([0.8, 0.3], "negative"),
        ([0.1, 0.9], "negative"),
    ]

    assert sentiment.evaluate(centroids, examples) == {
        "positive": (1, 1),
        "negative": (1, 2),
    }
    assert sentiment.mood(centroids, [v for v, _ in examples]) == {
        "positive": 2,
        "negative": 1,
        "neutral": 0,
    }
