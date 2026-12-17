# Asking my saved news by meaning: RAG in plain Python on a laptop

November 2026 · Phase 3 of [the roadmap](../../ROADMAP.md)

## The problem

Every morning a local pipeline collects AI news from 16 sources into a SQLite database and posts a digest to Discord. A Discord bot, Kopi, answers questions about it. Kopi first found a story by the words its title shares with the question. That works for "what's new in GPT-6.2?" but fails for "how good is that AI that can smell things?", because the right title says "nose", not "smell", and it can only ever read one story.

The goal: ask about the news in my own words and get an answer built from several articles, with sources, and a score that shows whether it is better.

## The exam first

Before building anything, I wrote 24 test questions with known answers from the saved articles, so the exam could not be fitted to the answers later:

| Kind | Count | What it tests |
|---|---|---|
| fact | 8 | One clear fact from one article |
| vague | 6 | The story described in other words than its title |
| multi | 5 | An answer that needs several articles |
| absent | 5 | Not in the news: the right answer is "I couldn't find that" |

A reply is right when it contains the required words (for example "Wiltschko" for "who founded Osmo?"), or, for an absent question, says it does not know. The questions are asked as of 19 November 2026, so news that arrives later cannot change the score.

## How it works

```text
question ──► embed ──► compare with every chunk ──► 8 closest ──► prompt ──► local model ──► answer [1][3] + links
```

1. **Chunks.** Each article is cut into pieces of 150 words that overlap by 30, so a sentence on a boundary is never lost.
2. **Embeddings.** A small local model, `embeddinggemma-2:270m` (378 MB), turns each chunk into 768 numbers that capture its meaning. Indexing 2,828 articles into 4,835 chunks took 134 seconds; the vectors are stored in SQLite.
3. **Retrieval.** The question is embedded the same way and compared with every chunk by cosine similarity, in plain Python, without a vector database or numpy: 0.45 seconds a search.
4. **Answer.** The closest chunks go into the prompt as numbered excerpts with their source and date. The chat model, `qwen3.5:9b`, answers only from them, cites excerpt numbers like [2], and says "I couldn't find that in the saved news." when they do not hold the answer. Each cited number becomes a link to its article.

The RAG code is 168 lines across three files, with tests for each step. Everything runs on a MacBook Air M5 with 16 GB of memory, with no cloud service and no cost per question.

## Results

| Method | fact | vague | multi | absent | **Total** | Time per answer |
|---|---|---|---|---|---|---|
| Title matching (baseline) | 7/8 | 1/6 | 1/5 | 5/5 | **14/24** | 8.0 s |
| RAG, 5 chunks | 8/8 | 4/6 | 1/5 | 5/5 | **18/24** | 13.5 s |
| RAG, 1 chunk per article | 5/8 | 4/6 | 1/5 | 3/5 | **13/24** | 10.4 s |
| RAG, 10 chunks (first run) | 8/8 | 5/6 | 1/5 | 5/5 | **19/24** | 22.0 s |

The biggest gain is on vague questions, from 1/6 to 4–5/6: search by meaning finds a story described in other words, which title matching cannot. No question that title matching answered was lost.

Retrieval was also scored on its own, before any answer is written: did a right source reach the prompt?

| Chunks given to the model | 5 | 7–10 | 12–15 |
|---|---|---|---|
| A right source found (of 19) | 16 | 17 | 18 |

(Title matching found one for 9 of 19.)

## What did not work, and what I learned from it

**One chunk per article: 18 → 13.** Multi questions needed more different articles, so I kept only the best chunk of each. Fact questions collapsed: "who founded Osmo?" lost the article's second chunk, which held the founder's name. Fact questions want depth, multi questions want breadth, and with five seats you cannot serve both. Reverted.

**The 19/24 was partly luck.** The model's replies vary a little between runs, so I ran the exam again: 5 chunks scored 18, 18 and 19; 10 chunks 19, 17 and 18; one run each of 7, 8, 12 and 15 chunks all scored 18. In this range the number of chunks does not change the answer score. Retrieval does improve with more chunks, so I chose 8: the fewest that keep the better retrieval, with a shorter and faster prompt than 10.

**The bottleneck moved.** With 12 chunks, every multi question gets a right source into the prompt, yet multi answers stay at 1/5: the prompt allows four sentences, and the Huang answer now names the resignation but has no room for the petition. The limit is no longer the search but the answer length.

**Update, 1 December 2026: that last conclusion was wrong.** I allowed six sentences instead of four and ran the exam twice: 18/24 both times, multi still 1/5, the same questions wrong, only longer answers (about 75 words against 57). Then I checked where each missing fact sits. "A right source in the prompt" meant the right article, not the right chunk: the chunk that holds the missing fact ranks 12th ("roadshow"), 17th ("petition"), 23rd ("Loblaw") and 38th ("rate limit"). The model never sees those facts, so no answer length can help, and 40 chunks would not fit the 4,096 tokens the model reads at once. The bottleneck is still the search, at the level of chunks within an article.

## Honest limits

- The checker looks for required words. By hand, about 20 of the 24 answers in the 5-chunk run are right: the chip-tracking and Anthropic IPO answers are correct but do not use the words the exam requires. In the one-chunk-per-article run, two "absent" replies said "do not contain" and "no mention", phrases the checker does not list. The exam stays unchanged so every score compares fairly.
- One vague question ("the AI assistant that did things nobody asked for and lied about it") is never retrieved; the model correctly says it could not find it.
- The prompt does not tell the model today's date, so "this week" in a live question relies on the excerpt dates.
- 24 questions is a small exam: a difference of one or two answers is within run-to-run variation.

## Where it is now

Kopi answered in Discord with RAG from 20 November 2026. Since 17 December it answers with the personal agent, and RAG is the agent's `search_news` tool: the code still puts the search's source links under the reply. The daily run indexes each day's new articles after sending the digest. How to run every step is in [the RAG guide](../guides/rag.md). Every score above is saved in [`evals/results/`](../../evals/results/) and every design choice, with its reason, in [`decisions.md`](../decisions.md).

Next ideas: a better search for questions about several stories (searching once for each part of the question, or reranking the closest chunks), and today's date in the prompt. The memory of past chats was built in Phase 6, with the same embed-and-search idea.
