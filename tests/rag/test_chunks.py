from datetime import UTC, datetime, timedelta

import pytest

from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles
from ai_workspace.core.storage.chunks import articles_without_chunks
from ai_workspace.rag import chunks


def words(count: int, start: int = 0) -> str:
    return " ".join(f"w{number}" for number in range(start, start + count))


def test_a_short_text_is_one_chunk():
    assert chunks.split_into_chunks("A short teaser.", size=150, overlap=30) == [
        "A short teaser."
    ]


def test_a_long_text_is_cut_into_overlapping_chunks_of_the_given_size():
    pieces = chunks.split_into_chunks(words(25), size=10, overlap=3)

    assert pieces == [words(10, 0), words(10, 7), words(10, 14), words(4, 21)]


def test_no_chunk_is_only_the_overlap_of_the_one_before():
    assert chunks.split_into_chunks(words(17), size=10, overlap=3) == [
        words(10, 0),
        words(10, 7),
    ]


def test_empty_text_has_no_chunks():
    assert chunks.split_into_chunks("   ", size=10, overlap=3) == []


@pytest.mark.parametrize("overlap", [10, 12])
def test_the_overlap_must_be_smaller_than_a_chunk(overlap):
    with pytest.raises(ValueError, match="overlap"):
        chunks.split_into_chunks(words(30), size=10, overlap=overlap)


def test_document_and_query_get_the_labels_the_model_expects():
    assert (
        chunks.as_document("A title", "Some text.")
        == "title: A title | text: Some text."
    )
    assert chunks.as_document("", "Some text.") == "title: none | text: Some text."
    assert chunks.as_query("smell AI?") == "task: search result | query: smell AI?"


def test_every_article_is_chunked_and_embedded_once(monkeypatch, database):
    batches = []

    def fake_embed(texts):
        batches.append(texts)
        return [[float(number), 1.0] for number in range(len(texts))]

    moment = datetime.now(UTC) - timedelta(days=40)  # old posts are indexed too
    article = Article(
        "Example",
        "https://example.com/a",
        "A title",
        moment.isoformat(timespec="seconds"),
        f"<p>{words(25)}</p>",
    )
    save_new_articles(database, [article])
    monkeypatch.setattr(config, "CHUNK_WORDS", 10)
    monkeypatch.setattr(config, "CHUNK_OVERLAP_WORDS", 3)
    monkeypatch.setattr(chunks, "embed", fake_embed)

    first = list(chunks.index_articles(database))
    second = list(chunks.index_articles(database))

    assert first == [(article, 4)]
    assert second == []
    assert batches == [
        [
            chunks.as_document("A title", piece)
            for piece in chunks.split_into_chunks(words(25), 10, 3)
        ]
    ]
    assert articles_without_chunks(database, config.EMBED_MODEL) == []


def test_a_post_with_no_text_is_still_indexed_by_its_title(monkeypatch, database):
    article = Article("Example", "https://example.com/b", "Only a title", None, "")
    save_new_articles(database, [article])
    embedded = []

    def fake_embed(texts):
        embedded.extend(texts)
        return [[1.0, 0.0]]

    monkeypatch.setattr(chunks, "embed", fake_embed)

    assert list(chunks.index_articles(database)) == [(article, 1)]
    assert embedded == [chunks.as_document("Only a title", "Only a title")]
