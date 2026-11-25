from ai_workspace.core.storage.articles import (
    save_new_articles,
)
from ai_workspace.core.storage.chunks import (
    articles_without_chunks,
    load_chunks,
    save_chunks,
    vector_from_bytes,
)


def test_chunks_are_saved_with_their_vectors_once_per_model(database, article):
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
    assert vector_from_bytes(rows[1][2]) == [2.0, 0.25]


def test_chunks_are_loaded_with_their_article_up_to_a_time(database, article):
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
