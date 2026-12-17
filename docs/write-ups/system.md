# How the whole AI workspace fits together

*Written 16 Dec 2026, at the end of Phase 6; updated 17 Dec when the student took over topic labels and Phase 7 put the stock report and the agent into daily use.*

This workspace is six small tools on one 16 GB MacBook Air with no fan. Every model runs locally through Ollama, and nothing is paid for. Each tool has a guide in [`docs/guides/`](../guides/); this page shows how they connect, and what they taught.

## One picture

```text
                     scripts/        (thin entry points: load settings, wire the parts, run)
   run_daily   chat_bot   agent   stock_report   train_*   score_*   ask
       │           │        │          │            │         │
       │           └────┬───┘          │            │         │
       │                ▼              │            │         │
       │          assistant.py         │            │         │   (wires the tools into the agent, once)
       │                │              │            │         │
       ▼                ▼              ▼            ▼         ▼
   digest/  chat/  rag/  agent/     stocks/     finetune/          (features: never import each other)
       │      │     │      │           │            │
       └──────┴─────┴──────┴─────┬─────┴────────────┘
                                 ▼
   core/   config · llm · web · webhook · feeds · text · vectors · split · exam · storage/
             │       │      │       │                                          │
             │       ▼      ▼       ▼                                          ▼
             │    Ollama  the web  Discord                          data/news.db (SQLite)
             ▼
          .env (secrets, never in Git)
```

Imports point one way: scripts → features → `core/`. When two features must work together, a script wires them. The agent is the one place where many features meet, and it runs from two scripts (the terminal and Kopi), so its wiring lives once in `src/ai_workspace/assistant.py`, which only scripts import. So a feature can be read, tested and changed on its own.

`core/` has one owner for each outside thing. `llm.py` is the only code that talks to a model, `web.py` the only code that downloads, `webhook.py` the only code that posts to Discord, and `storage/` the only code that touches the database, with one file per kind of record. Changing a model is one line in `config.py`.

## The six tools

| Phase | Tool | What it does each day or on demand | Its number |
|---|---|---|---|
| 1 | News digest | Fetches 16 feeds, labels topics, summarizes, writes an overview and top five, posts to Discord at 8:00 | sent every day since mid-November |
| 1.5 | Kopi | A Discord bot: answers with the agent since 17 Dec, resends a day's digest | first agent answer in 21 s |
| 3 | RAG | Searches every saved article by meaning and answers with sources | 18/24 on a fixed test, against 14/24 for title matching |
| 4 | Fine-tuned student | A 0.8B model taught topic labels by `gemma4:12b`; labels the digest's topics since 17 Dec | 198/234 unseen posts, against 199 for the 9b, 20 times faster |
| 5 | Stock helper | Prices and figures in code, headline summaries by the model, headline mood by a small sentiment model; posted to Discord every morning since 17 Dec | sentiment 61% vs 39% for always saying negative |
| 6 | Agent | Answers a question by choosing among four tools, and remembers past chats | right tools in 3 of 3 real questions, 18–38 s each |

## Four ideas that hold it together

**1. A pipeline is plain functions in a row.** The digest is fetch → label → summarize → brief → build → send → index, and each step takes data in and returns data out. The same parts are reused: the stock helper's news uses the digest's feed parser (`core/feeds.py`), the student's test split is reused for the sentiment model (`core/split.py`), and the agent's memory is the RAG idea (embed, then the nearest by cosine, `core/vectors.py`) applied to past chats.

**2. Code calculates, the model explains.** Every price change, score and count is Python. The model writes summaries and answers, and its output is untrusted: the agent can only run a tool from a fixed list with exactly its own text arguments, and a note title is cut to letters, digits and dashes so it cannot leave `data/agent/notes`.

**3. One model at a time, never the same work twice.** The Mac holds one chat model at a time, so each script frees a model when it is done with it (the agent's memory leak of the embedding model was found this way in its first run, and fixed with a test). Summaries, topics, embeddings, teacher labels and headline sentiments are stored, and only new items are processed: the second sentiment run labels only that day's new headlines.

**4. The code keeps the record, not the model.** In its first real questions the agent dropped the news search's source links and once named a tool it had not used. Both were fixed the same way: the code that did the work writes the record. The source links of each search go under the reply, and the last line, "Tools used", comes from what actually ran.

## Everything was measured

Each phase started with a test before any change: 24 news questions for RAG, 127 held-out posts for the student, 109 held-out headlines for the sentiment model. Every score is in `evals/results/` with its model and settings, so a claim of "better" points to a file. The scores also corrected two of my own claims: the student's first 83% was on a business-heavy test set (74% on all 234 unseen posts), and the second training run looked fine by its loss but had collapsed to answering "business" for everything. The third run, at a learning rate in between, matched the 9b, and only then did the digest switch to it.

## What this Mac can and cannot do

- A 9B chat model answers in 8–20 seconds; the whole stock report takes 36 seconds and an agent question 18–38 seconds.
- LoRA fine-tuning a 0.8B model works, at batch 2 with gradient checkpointing, about 53 minutes for 660 steps. Batch 4 runs out of memory.
- The teacher labelling 520 headlines took about 10 minutes; every result is saved at once, so a stopped run loses nothing.

## Honest limits

- The news and stock data come from free sources. Yahoo's chart data is unofficial and may change; Google News feeds are for personal use only.
- The agent's answers are as good as its tools: it trusts the stock report and the RAG answer, and it has no way to check the news itself.
- The stock report is research, not advice, and says so.
- The fine-tuned student matches every one of its training posts, so it may partly have memorized them. Its score on posts that arrive after 17 Dec is the real test.

## What to read next

- [The README](../../README.md): what it does, setup, and every script.
- [The guides](../README.md#guides): how to run each tool.
- [The RAG write-up](rag.md): Phase 3 in detail.
- [The fine-tuning write-up](fine-tuning.md): Phase 4 in detail.
- [decisions.md](../decisions.md): every design choice with its date and reason, grouped by area.
