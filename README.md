# AI Workspace

A personal AI workspace that runs entirely on local models on a 16 GB MacBook Air, with no paid API. It was built in phases, each one a tool for daily use: an AI news digest, a Discord bot, search over saved news (RAG), a fine-tuned small model, a stock report and a personal agent.

**Highlights**

- **Everything runs on a laptop.** Open models through Ollama, one at a time, in 16 GB of memory.
- **Everything is measured.** Each tool was scored on a fixed test before and after each change, and every score is kept in `evals/results/`.
- **Plain Python, no frameworks.** RAG, the agent loop and the sentiment model are each short enough to read in one sitting.
- **A 0.8B model taught by a 12B one** labels topics as well as a 9B model, 20 times faster.

- **How to run each tool:** [the guides](docs/README.md#guides)
- **What each phase taught, with numbers:** [the write-ups](docs/README.md#write-ups), starting with [how the whole system fits together](docs/write-ups/system.md)
- **Every design choice and its reason:** [docs/decisions.md](docs/decisions.md)

## What it does

Phase 2 was a portfolio site and moved to its own project, so the numbering skips it.

| Phase | Tool | Runs | A number |
|---|---|---|---|
| 1 | **News digest**: fetches 16 AI news sources, labels, summarizes and ranks the posts, and posts an overview, the top five and a list by topic to Discord ([guide](docs/guides/digest-and-kopi.md)) | every morning | sent daily since 14 Nov 2026 |
| 1.5 | **Kopi**, a Discord bot: answers questions with the agent below, and resends a day's digest ([guide](docs/guides/digest-and-kopi.md#chat-with-kopi)) | always on | first agent answer in 21 s |
| 3 | **RAG**: searches every saved article by meaning and answers with sources ([guide](docs/guides/rag.md), [write-up](docs/write-ups/rag.md)) | inside Kopi, or on demand | 18/24 on a fixed test, against 14/24 for title matching |
| 4 | **Fine-tuned student**: a 0.8B model taught topic labels by a 12B teacher, now labelling the digest ([guide](docs/guides/fine-tuning.md), [write-up](docs/write-ups/fine-tuning.md)) | every morning | 198/234 unseen posts, against 199 for the 9B model, 20 times faster |
| 5 | **Stock report**: figures calculated by code, headline summaries by the model, headline mood by a small sentiment model, posted to Discord ([guide](docs/guides/stocks.md)) | every morning | sentiment 61%, against 39% for always guessing |
| 6 | **Personal agent**: picks among four tools (digest, news search, stock report, notes) and remembers past chats ([guide](docs/guides/agent.md)) | inside Kopi, or on demand | right tools in its first real questions, 10–40 s each |

## Setup

Requires macOS on Apple Silicon, [Homebrew](https://brew.sh), and about 17 GB of free disk space for the models.

```bash
brew install uv ollama pyright
brew services start ollama
ollama pull qwen3.5:9b
ollama pull gemma4:12b
ollama pull embeddinggemma-2:270m
uv sync
cp .env.example .env
```

- `uv sync` installs the right Python version and every dependency into `.venv/`.
- **The models:** `qwen3.5:9b` writes, `gemma4:12b` is the teacher for Phases 4 and 5, and `embeddinggemma-2:270m` turns text into vectors for search. Ollama keeps them in `~/.ollama/models`, never in this folder.
- **The topic model** of the digest, `qwen3.5-0.8b-topics3`, is trained on your own Mac ([guide](docs/guides/fine-tuning.md)) and cannot be downloaded. Until you train your own, set `TOPIC_MODEL = MODEL` in `src/ai_workspace/core/config.py`.
- **Discord is optional.** Every step runs without it; only sending the digest and the report, and Kopi, need it. To use it, fill in the webhook address and the bot token in `.env`; the file explains where to find each. It stays out of Git.

Check that a model answers:

```bash
uv run scripts/ask.py "In two sentences, what is retrieval-augmented generation?"
```

## Daily use

```bash
scripts/schedule.sh on
scripts/kopi.sh on
```

The first line runs the digest and then the stock report every morning from 8:00, and posts both to Discord. The second keeps Kopi running in the background, so you can mention it in Discord with a question. Each takes `off` and `status` too. Logs: `data/logs/daily.log` and `~/Library/Logs/ai-workspace/kopi.log`.

## Every script

Run each with `uv run scripts/<name>`. The guides explain each one in full.

| Tool | Script | What it does |
|---|---|---|
| Any | `ask.py "question"` | Asks the chat model one question |
| Digest | `run_daily.py` | The whole morning: digest, index, stock report (started by `schedule.sh`) |
| Digest | `fetch_news.py` | Saves new posts from the 16 sources |
| Digest | `label_topics.py` | Gives each new post a topic, with the fine-tuned model |
| Digest | `summarize_news.py` | Writes a two-sentence summary of each new post |
| Digest | `brief_digest.py` | Picks the top five and writes the day's overview |
| Digest | `build_digest.py` | Lays out the day's digest as Discord messages |
| Digest | `send_digest.py` | Posts the digest to Discord, once |
| Kopi | `chat_bot.py` | Runs Kopi until Ctrl+C (`kopi.sh` runs it in the background) |
| RAG | `index_news.py` | Cuts new articles into chunks and embeds them |
| RAG | `score_retrieval.py` | Scores the search alone on the 24 test questions |
| RAG | `score_answers.py rag` | Scores whole answers on the 24 test questions |
| RAG | `sweep_seats.py` | Scores answers with different numbers of chunks |
| Fine-tuning | `label_with_teacher.py` | Has the teacher label posts and split them for good |
| Fine-tuning | `make_dataset.py` | Writes the training and validation examples |
| Fine-tuning | `train_student.py` | Fine-tunes the student with LoRA (about 50 minutes) |
| Fine-tuning | `export_student.py` | Merges the training into the model and imports it into Ollama |
| Fine-tuning | `score_student.py` | Scores a model's topics against the teacher's |
| Stocks | `fetch_prices.py` | Downloads two years of daily closes |
| Stocks | `fetch_stock_news.py` | Saves a week of headlines per company |
| Stocks | `train_sentiment.py` | Has the teacher label headlines, then trains and scores the sentiment model |
| Stocks | `stock_report.py` | Writes the day's report, as Markdown and as Discord messages |
| Stocks | `send_stock_report.py` | Posts the report to Discord, once |
| Agent | `agent.py "question"` | Asks the agent in the terminal |

Four shell scripts run without `uv run`: `scripts/schedule.sh` and `scripts/kopi.sh` turn the background jobs on and off, `scripts/check.sh` runs the checks, and `scripts/export_public.sh <folder>` makes the public copy of the repository (private notes left out, commit addresses and time zones hidden).

## Checks

```bash
scripts/check.sh
```

This runs the formatter and linter (ruff), the type checker (pyright), the unused-code finder (vulture) and the tests (pytest), and stops at the first failure. Everything must pass before a change counts as done. Model scores are not part of it: they are run by hand and saved in `evals/results/`.

Every commit is also scanned for leaked keys with [Betterleaks](https://github.com/betterleaks/betterleaks), and a find stops the commit. A new clone needs this switched on once:

```bash
brew install betterleaks
git config core.hooksPath .githooks
```

## Layout

| Path | Contents |
|---|---|
| `src/ai_workspace/` | The Python package. Shared code lives in `core/`; each tool has its own subpackage: `digest/`, `chat/`, `rag/`, `finetune/`, `stocks/` and `agent/`. `assistant.py` wires the tools into the agent. |
| `tests/` | Tests, mirroring `src/` and `scripts/` |
| `scripts/` | The commands above: each one loads settings, connects the parts and runs |
| `evals/` | The test questions and every recorded score |
| `docs/` | The guides, the write-ups and the decisions ([index](docs/README.md)) |
| `data/` | The local database, saved digests, stock reports, fine-tuning files and the agent's notes. Created on first run and kept out of Git. |

## Licence

[MIT](LICENSE): use, change and share the code freely, keeping the copyright notice. The news, prices and headlines the tools download belong to their publishers and stay out of this repository; only the test results in `evals/` quote article titles and links, to show what each answer was built from.
