# AI Workspace

A personal AI workspace that runs on local models on a 16 GB MacBook Air. It is built in phases, each one a tool for daily use: an AI news digest, question answering over saved articles (RAG), a fine-tuned small model, a stock research helper and a personal agent.

The plan and current progress are in [ROADMAP.md](ROADMAP.md). Design decisions and their reasons are in [docs/decisions.md](docs/decisions.md).

## What it does

| Phase | Tool | Runs | A number |
|---|---|---|---|
| 1 | **News digest**: fetches 16 AI news sources, labels, summarizes and ranks the posts, and posts an overview, the top five and a list by topic to Discord | every morning | sent daily since 14 Nov 2026 |
| 1.5 | **Kopi**, a Discord bot: answers questions with the agent below, and resends a day's digest | always on | — |
| 3 | **RAG**: searches every saved article by meaning and answers with sources ([write-up](docs/rag-write-up.md)) | on demand, and inside Kopi | 18/24 on a fixed test, against 14/24 for title matching |
| 4 | **Fine-tuned student**: a 0.8B model taught topic labels by a 12B teacher, now labelling the digest ([write-up](docs/finetune-write-up.md)) | every morning | 198/234 unseen posts, against 199 for the 9B model, 20 times faster |
| 5 | **Stock report**: figures calculated by code, headline summaries by the model, headline mood by a small sentiment model | every morning | sentiment 61%, against 39% for always guessing |
| 6 | **Personal agent**: picks among four tools (digest, news search, stock report, notes) and remembers past chats | on demand, and inside Kopi | right tools in its first real questions, 10–40 s each |

How the pieces fit together, and what building them taught: [docs/system-write-up.md](docs/system-write-up.md). Everything runs on the Mac; no paid API is used.

## Setup

Requires macOS on Apple Silicon, [Homebrew](https://brew.sh), and about 17 GB of free disk space for the models.

```bash
brew install uv ollama
brew services start ollama
ollama pull qwen3.5:9b
ollama pull gemma4:12b
ollama pull embeddinggemma-2:270m
uv sync
```

`uv sync` installs the right Python version and every dependency into `.venv/`. `qwen3.5:9b` writes, `gemma4:12b` is the teacher for Phases 4 and 5, and `embeddinggemma-2:270m` turns text into vectors for search. The digest's topic model, `qwen3.5-0.8b-topics3`, is trained on this Mac (Phase 4) and cannot be downloaded; until you train your own, set `TOPIC_MODEL = MODEL` in `src/ai_workspace/core/config.py`. The Discord parts need a webhook and a bot token in `.env` (see `.env.example`).

## Try it

```bash
uv run scripts/ask.py "In two sentences, what is retrieval-augmented generation?"
```

The answer comes from the model named in `src/ai_workspace/core/config.py`, running on this Mac through Ollama.

```bash
uv run scripts/fetch_news.py
```

This reads every source listed in `src/ai_workspace/digest/sources.toml` and saves the posts it has not seen before in `data/news.db`. Running it again saves nothing twice.

```bash
uv run scripts/summarize_news.py
```

This has the local model write a two-sentence summary of each post from the last two days that has enough text to need one. Summaries are saved, so a post is never summarized twice.

```bash
uv run scripts/label_topics.py
```

This has the local model give each post from the last two days one topic: models, tools, research, business or engineering. Topics are saved, so a post is labelled only once.

```bash
uv run scripts/brief_digest.py
```

This has the local model pick today's five most important stories, one per event, and write a three-sentence overview of the day. If the overview runs past 60 words, the code keeps only the whole sentences that fit. Both are saved, so the model does this once a day.

```bash
uv run scripts/build_digest.py
```

This lays out today's digest as Discord messages and saves them in `data/digests/`: the overview first, then the top stories as cards (each in a message of its own), then every other post as one line under its topic, such as 🚀 New models or 🔬 Research. Each post appears in one day's digest only, and running it again on the same day gives the same file.

```bash
uv run scripts/send_digest.py
```

This sends today's digest to a Discord channel. It needs the channel's webhook address: copy `.env.example` to `.env` and paste the address there. A day's digest is sent only once. Each message is recorded as soon as Discord accepts it, so if a send stops halfway (a timeout, no internet), the next run posts only the rest instead of the whole digest again.

## Automatic daily run

```bash
scripts/schedule.sh on
```

This asks macOS to start `scripts/run_daily.py` at the top of every hour while the Mac is awake, and once more when it wakes if an hour was missed. The runner does the steps above on its first start at or after 8:00 and does nothing for the rest of the day, so the Mac does not have to stay on. After sending, it unloads the chat model and indexes the new articles for search by meaning, so Kopi can find today's news. Then it writes the stock report and posts it to the same channel: the figures first, lined up in a code block, then one message per company. The report has its own record of being sent, so if it fails, the next hour tries only the report. The first scheduled report, on 17 Dec 2026, took 42 seconds. `scripts/schedule.sh off` turns it off, and `scripts/schedule.sh status` says which it is. The log is `data/logs/daily.log`.

## Chat with Kopi in Discord

```bash
uv run scripts/chat_bot.py
```

This connects the Discord bot Kopi and keeps it running until you press Ctrl+C. Mention it in your server with a question about the news, such as `@Kopi what happened with Nvidia this week?`. Since 17 Dec 2026 Kopi answers with the personal agent (see below): it can read today's digest, search every saved article by meaning, read the stock report and save a note, and it remembers past chats. When it searched the news, the articles behind that answer are listed underneath, numbered as the search cited them, and the last line says which tools it used. An answer takes about 10–40 seconds. Ask it to resend the news and it posts a saved digest again in that channel, without the model: the newest one, or the day you name (today, yesterday, a weekday, or a date like 18 Nov, 18/11 or 2026-11-18). It answers only the person who created it on the [Discord developer site](https://discord.com/developers/applications), and only messages that mention it. It needs the bot's token in `.env` as `DISCORD_BOT_TOKEN`; on its first start it prints the link that adds it to a server.

To keep Kopi running in the background instead:

```bash
scripts/kopi.sh on
```

This asks macOS to start Kopi now and every time you log in, and to restart it 30 seconds after it stops for any reason. `scripts/kopi.sh off` stops it, and `scripts/kopi.sh status` says which it is. Its log is `~/Library/Logs/ai-workspace/kopi.log`. Waiting for a question, Kopi uses about 80 MB; the model takes about 8 GB while it answers and is unloaded after five quiet minutes.

## Ask the news by meaning (RAG, Phase 3)

```bash
ollama pull embeddinggemma-2:270m
uv run scripts/index_news.py
```

This cuts every saved article into chunks of about 150 words and turns each chunk into 768 numbers that capture its meaning, using a small local embedding model (378 MB). Chunks are saved, so a second run only does new articles. All 2,828 articles took about two minutes.

```bash
uv run scripts/score_retrieval.py
```

This searches by meaning for each of the 24 test questions in `evals/news_questions.toml` and checks whether the eight closest chunks come from a right source. It found one for 17 of the 19 questions that have an answer, in under half a second each.

The answer step (`src/ai_workspace/rag/answer.py`) puts those eight chunks into the prompt as numbered excerpts with their source and date. The local model answers only from them, writes the excerpt number after each fact, like [2], and says it couldn't find the answer when the excerpts don't hold it. Each cited number becomes a link to its article under the answer. An answer takes about 10–30 seconds.

```bash
uv run scripts/score_answers.py title-match
uv run scripts/score_answers.py rag
```

This asks the 24 test questions with one way of answering, marks each reply and saves the score in `evals/results/`. Add a model name, such as `uv run scripts/score_answers.py rag gemma4:12b`, to try another installed model; its name then goes into the result file. `title-match` is today's Kopi, which finds one story by its title words; `rag` searches by meaning and answers from the closest chunks. With `qwen3.5:9b`, title matching scored 14/24 and RAG about 18/24. `gemma4:12b` also scored 18/24 with RAG, twice, missing the same six questions, but took 28–34 s an answer against 22 s, so `qwen3.5:9b` stays.

```bash
uv run scripts/sweep_seats.py 2 5 10
```

This scores RAG with different numbers of chunks (here 5 and 10), two runs each, because the model's replies vary a little between runs. Every count from 5 to 15 averaged about 18/24, while more chunks made answers slower; 8 is used, the fewest that find a right source for 17 of the 19 answerable questions. The number is `TOP_CHUNKS` in `src/ai_workspace/core/config.py`.

## Teach a small model (Phase 4)

```bash
uv run scripts/label_with_teacher.py
```

This has the bigger model, `gemma4:12b` (the teacher), give a topic to every post since 17 Nov 2026, the same way the digest labels topics. A small model will later be fine-tuned to copy these labels. Every post is put in the training set or, for one in five, the test set, decided by its web address so the split never changes. Labels are saved at once, so the run can be stopped and started again. At the end it says how often the digest's model already agrees with the teacher. The first run labelled 622 posts in about 20 minutes (495 for training, 127 for testing), and `qwen3.5:9b` agreed with the teacher on 81% of them; run it while the Mac is plugged in and idle, not around 8:00.

```bash
uv run scripts/score_student.py
uv run scripts/score_student.py qwen3.5:9b
```

This has a model label the same posts and counts how often it agrees with the teacher on the test posts only, saving the result in `evals/results/`. With no model named it scores the fine-tuned student. Before fine-tuning, the student (`qwen3.5:0.8b`, since deleted) agreed on 31% of the 127 test posts, below the 49% of always answering business, while `qwen3.5:9b` agreed on 87%.

```bash
uv run scripts/make_dataset.py
uv run scripts/train_student.py
```

The first script turns each training post into a chat example: the digest's topic prompt as the question and the teacher's topic as the answer. 440 go to `data/finetune/train.jsonl`, and 55 to `valid.jsonl`, which training only checks against. The 127 test posts are left out. The second script fine-tunes the student with LoRA through `mlx-lm` on the Mac's GPU. LoRA trains a small set of extra weights (3.6 million, under 0.5% of the model) instead of all of it. The student's original weights come from Hugging Face (`Qwen/Qwen3.5-0.8B`, 1.75 GB, downloaded once into `~/.cache/huggingface`). The adapters are saved in `data/finetune/adapters`, with a checkpoint every 50 steps. Give a small number of steps, such as `train_student.py 10`, to check that everything works in a few minutes. Train while the Mac is plugged in and no Ollama model is loaded. The first full run (220 steps of 2 examples) took 36 minutes, and the validation loss fell from 4.80 to 0.11.

```bash
uv run scripts/export_student.py
uv run scripts/score_student.py qwen3.5-0.8b-topics3
```

The first script adds the trained adapters into a copy of the student's original weights (`data/finetune/<name>/`, 1.6 GB) and imports it into Ollama under the name in `TUNED_STUDENT_MODEL`, stored at the same 8-bit format as Ollama's own `qwen3.5:0.8b` (1.3 GB). It takes a few seconds. From then on it is an ordinary Ollama model, so the second line scores it like any other. After fine-tuning, the student agreed with the teacher on 105 of the 127 test posts (83%), up from 31%, close to the 87% of `qwen3.5:9b` at a tenth of its size. It labelled 674 posts in under two minutes.

That 83% flattered it: the test set is half business posts, its favourite answer, and on all 234 posts it never trained on it scored 74% against 85% for `qwen3.5:9b`. A second run, three passes at learning rate 1e-4, collapsed to answering business for everything (44%). The third, three passes at 3e-5 (47 minutes), agrees on 198 of 234 against the 9b's 199, and labels a post in 0.04 s with 3.4 GB loaded against 0.86 s and 12.5 GB. So the digest now takes its topics from it: `TOPIC_MODEL` in `config.py` is `qwen3.5-0.8b-topics3`. The whole story is in [docs/finetune-write-up.md](docs/finetune-write-up.md).

## Stock research helper (Phase 5)

```bash
uv run scripts/fetch_prices.py
uv run scripts/fetch_stock_news.py
uv run scripts/stock_report.py
```

The watchlist is `WATCHLIST` in `src/ai_workspace/core/config.py`: five AI-related companies (Nvidia, Microsoft, Alphabet, AMD and TSMC). The first script downloads a year of daily closing prices for each from Yahoo Finance's chart data (free and without a key, but unofficial, so once a day) and prints the latest close and how it moved. The second reads a week of news headlines per company from a Google News search feed, with the same feed reader the digest uses, and saves the new ones. The third writes the report to `data/reports/DATE-stocks.md`: a table of figures (day, week, month and year change, and how far below the year's high), then a short summary of each company's headlines by the local model. Every number is calculated by code; the model only summarizes the headlines and is told not to give advice or guess prices. Yahoo fills in a day's close some hours after the market shuts, so a morning report shows the close of two days before.

```bash
uv run scripts/send_stock_report.py
```

This posts today's report to Discord, once, as `stock_report.py` saved it in `data/reports/` (as Discord messages, beside the Markdown). The daily run does this itself.

```bash
uv run scripts/train_sentiment.py
```

This trains a small sentiment model for the headlines (the optional machine-learning task of Phase 5). The teacher, `gemma4:12b`, says whether each headline is good, bad or neither for the company's shareholders, and each headline's title is embedded with `embeddinggemma-2:270m`. The model is plain Python: one average vector per sentiment, and a headline gets the sentiment whose average is closest in meaning. It learns from the training part of the headlines (split by web address, as in Phase 4) and is scored on the test part against always giving the commonest answer; the result goes to `evals/results/`. The report then ends each company's news with its headline mood: how many of the week's headlines the model calls positive, negative and neutral, counted by code.

The first real run, on 16 Dec 2026, saved 520 headlines; the teacher labelled them in about 10 minutes (187 negative, 168 neutral, 165 positive). Trained on 411, the sentiment model agreed with the teacher on 67 of the 109 test headlines (61%), against 39% for always saying negative. The whole report then took 36 seconds.

## Personal agent (Phase 6)

```bash
uv run scripts/agent.py "How did Nvidia's stock do this week, and what does the news say about why?"
```

The agent answers a question by using the workspace's own tools, in a loop of plain Python (`src/ai_workspace/agent/loop.py`): the model (`qwen3.5:9b`) may ask for a tool, the code runs it and hands back the result, and this repeats until the model answers, five rounds at most. It has four tools: today's digest, a search of all saved news by meaning (the RAG answer behind Kopi), the newest stock report, and saving a note. It can write only in `data/agent/notes`, and it has no shell, no file reading, no email and no passwords. A tool request is model output, so only a listed tool runs, with exactly its own text arguments.

Every chat is remembered: the question and answer are embedded together and saved, and the three past chats closest in meaning to a new question are put in its prompt, so it can answer "what did I ask you earlier?". In the first real run, on 16 Dec 2026, it answered a stock question with the stock report in 20 seconds, read the digest and saved a note in 38 seconds, and answered a question about the earlier chats from memory alone in 19 seconds.

## Checks

```bash
scripts/check.sh
```

This runs the formatter and linter (ruff), the type checker (pyright, installed with `brew install pyright`), the unused-code finder (vulture) and the tests (pytest). Everything must pass before a task counts as done.

## Layout

| Path | Contents |
|---|---|
| `src/ai_workspace/` | The Python package. Shared code lives in `core/`; each tool has its own subpackage: `digest/`, `chat/`, `rag/`, `finetune/`, `stocks/` and `agent/`. |
| `tests/` | Tests, mirroring `src/` |
| `scripts/` | Small commands run by hand |
| `data/` | The local database, saved digests, stock reports, fine-tuning files and the agent's notes. Created on first run and kept out of Git. |
| `docs/decisions.md` | Dated design decisions |
| `.claude/` | Settings, hooks and skills for working on this project with Claude Code |

Model files are not part of this repository. Ollama keeps them in `~/.ollama/models`.
