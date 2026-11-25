from datetime import UTC, datetime

import pytest

from ai_workspace.core.storage.articles import Article, save_new_articles
from ai_workspace.core.storage.chunks import save_chunks
from ai_workspace.rag import retrieve
from ai_workspace.rag.chunks import as_query

UNTIL = datetime(2026, 11, 19, tzinfo=UTC)


def article(name: str) -> Article:
    return Article(
        "Example", f"https://example.com/{name}", name, "2026-11-10T00:00:00+00:00", ""
    )


def test_cosine_similarity_is_1_for_the_same_direction_and_0_for_unrelated():
    assert retrieve.cosine([1.0, 2.0], [2.0, 4.0]) == pytest.approx(1.0)
    assert retrieve.cosine([1.0, 0.0], [0.0, 3.0]) == pytest.approx(0.0)
    assert retrieve.cosine([1.0, 1.0], [1.0, 0.0]) == pytest.approx(0.7071, abs=1e-4)


def test_a_zero_vector_is_similar_to_nothing():
    assert retrieve.cosine([0.0, 0.0], [1.0, 0.0]) == 0.0


def test_the_closest_chunks_come_first_and_only_the_top_ones_are_kept(
    monkeypatch, database
):
    smell, chips, ceo = article("smell"), article("chips"), article("ceo")
    save_new_articles(database, [smell, chips, ceo])
    model = retrieve.config.EMBED_MODEL
    save_chunks(database, smell.url, model, [("An AI nose.", [1.0, 0.1])])
    save_chunks(database, chips.url, model, [("Chip tracking.", [0.0, 1.0])])
    save_chunks(database, ceo.url, model, [("A new CEO.", [0.6, 0.8])])
    queries = []

    def fake_embed(texts):
        queries.extend(texts)
        return [[1.0, 0.0]]

    monkeypatch.setattr(retrieve, "embed", fake_embed)

    hits = retrieve.search("that AI that can smell?", database, UNTIL, top=2)

    assert queries == [as_query("that AI that can smell?")]
    assert [hit.chunk.text for hit in hits] == ["An AI nose.", "A new CEO."]
    assert hits[0].score > hits[1].score


def test_nothing_is_searched_when_nothing_is_indexed(monkeypatch, database):
    monkeypatch.setattr(
        retrieve, "embed", lambda texts: pytest.fail(f"embedded {texts}")
    )

    assert retrieve.search("anything?", database, UNTIL, top=5) == []
