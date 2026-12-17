# Guide: asking the news by meaning (RAG, Phase 3)

RAG (retrieval-augmented generation) means: first find the saved text that fits a question, then have the model answer only from that text, citing it. Kopi and the agent's `search_news` tool both use it.

## Build the index

```bash
uv run scripts/index_news.py
```

This cuts every saved article into chunks of about 150 words and turns each chunk into 768 numbers that capture its meaning, using the local embedding model `embeddinggemma-2:270m` (378 MB). Chunks are saved, so a second run only does new articles. All 2,828 articles took about two minutes. The daily run does this after the digest is sent.

## How an answer is made

The question is embedded the same way, and the 8 chunks closest in meaning (`TOP_CHUNKS`) go into the prompt as numbered excerpts with their source and date. The model answers only from them, writes the excerpt number after each fact, like [2], and says it couldn't find the answer when the excerpts don't hold it. Each cited number becomes a link to its article under the answer. The code is `src/ai_workspace/rag/answer.py`; an answer takes about 10–30 seconds.

## Score it

The 24 test questions are in `evals/news_questions.toml`: facts, vague wording, several stories, and questions the news does not answer.

```bash
uv run scripts/score_retrieval.py
```

Checks, for each question, whether the 8 closest chunks come from a right source, before any answer is written. It found one for 17 of the 19 questions that have an answer, in under half a second each.

```bash
uv run scripts/score_answers.py title-match
uv run scripts/score_answers.py rag
```

Asks the 24 questions with one way of answering, marks each reply and saves the score in `evals/results/`. `title-match` is Kopi's first version, which found one story by its title words; `rag` searches by meaning. Add a model name, such as `uv run scripts/score_answers.py rag gemma4:12b`, to try another installed model.

```bash
uv run scripts/sweep_seats.py 2 5 10
```

Scores RAG with different numbers of chunks (here 5 and 10), two runs each, because the model's replies vary a little between runs.

## Numbers so far

| Method | Score (of 24) | Time per answer |
|---|---|---|
| Title matching | 14 | 8 s |
| RAG with `qwen3.5:9b` | about 18 | 13–22 s |
| RAG with `gemma4:12b` | 18, twice | 28–34 s |

Every chunk count from 5 to 15 averaged about 18/24, and more chunks were slower, so 8 is used: the fewest that find a right source for 17 of the 19 answerable questions. `qwen3.5:9b` stays because it is as good and faster.

## Read more

- [The RAG write-up](../write-ups/rag.md): the whole story, with what did not work.
- [decisions.md](../decisions.md), section "Search by meaning (RAG)".
