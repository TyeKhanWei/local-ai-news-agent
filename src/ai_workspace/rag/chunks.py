"""Cut articles into chunks and turn each chunk into numbers that capture its meaning.

Search by meaning compares these numbers (an embedding) with the numbers of a
question. Each chunk is embedded once per embedding model and saved.
"""

import sqlite3
from collections.abc import Iterator

from ai_workspace.core import config
from ai_workspace.core.llm import embed
from ai_workspace.core.storage.articles import Article
from ai_workspace.core.storage.chunks import articles_without_chunks, save_chunks
from ai_workspace.core.text import plain_text


def split_into_chunks(text: str, size: int, overlap: int) -> list[str]:
    """Cut a text into pieces of `size` words, each starting with the last `overlap` words of the one before.

    A last piece that would hold only words already in the one before is left out.
    """
    if overlap >= size:
        raise ValueError(f"overlap ({overlap}) must be smaller than size ({size})")
    words = text.split()
    pieces = []
    for start in range(0, len(words), size - overlap):
        if start and start + overlap >= len(words):
            break  # only the overlap is left
        pieces.append(" ".join(words[start : start + size]))
    return pieces


# The labels EmbeddingGemma's documentation gives for search. They were written for
# the first version; for version 2 they are an unchecked guess.
def as_document(title: str, text: str) -> str:
    """Label a chunk the way the embedding model expects a searchable document."""
    return f"title: {title or 'none'} | text: {text}"


def as_query(question: str) -> str:
    """Label a question the way the embedding model expects a search query."""
    return f"task: search result | query: {question}"


def index_articles(database: sqlite3.Connection) -> Iterator[tuple[Article, int]]:
    """Chunk and embed every article not done yet with this embedding model, and save them.

    Old posts are included: the search covers all saved news, not just the recent days.
    Each article is saved as soon as it is done, so an interrupted run loses nothing.
    """
    for article in articles_without_chunks(database, config.EMBED_MODEL):
        pieces = split_into_chunks(
            plain_text(article.content), config.CHUNK_WORDS, config.CHUNK_OVERLAP_WORDS
        )
        if not pieces:
            pieces = [article.title]  # a post with no text is still found by its title
        vectors = embed([as_document(article.title, piece) for piece in pieces])
        save_chunks(
            database,
            article.url,
            config.EMBED_MODEL,
            list(zip(pieces, vectors, strict=True)),
        )
        yield article, len(pieces)
