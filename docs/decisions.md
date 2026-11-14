# Decisions

One dated line per decision, with the reason. Newest at the bottom.

- 2026-11-12 — Run models with Ollama. It serves an OpenAI-compatible API on localhost, so the code is not tied to one model or one runner.
- 2026-11-12 — Start with `qwen3.5:9b` and `gemma4:12b`. Both fit in 16 GB of memory. Published tests disagree on which is better, so a comparison on five real articles will decide.
- 2026-11-12 — One repository and one Python package with a shared `core/`. There is one environment to manage, and shared code has one home.
- 2026-11-12 — Python 3.14, managed by uv. It is the second-newest release, and the libraries planned for later phases (mlx, torch, numpy) publish builds for it.
- 2026-11-12 — ruff, vulture and pytest as project dependencies, run through `scripts/check.sh`. The versions are pinned in `uv.lock`, so a fresh clone gets the same checks.
- 2026-11-12 — The GitHub repository stays private for now. It is treated as public from the first commit, so it can be opened later without any cleanup.
- 2026-11-13 — Model calls use Python's standard library (`urllib`), not a client package. The request is one small JSON message, and writing it by hand shows how the API works. The address is fixed to `http://` in code, because `urllib` can also open local files.
- 2026-11-13 — `qwen3.5:9b` is the model in use for now. Either model can be set in `core/config.py`, and the comparison on real articles will decide.
- 2026-11-13 — The models' thinking step is off (`REASONING_EFFORT = "none"`). On one two-sentence question it cut the time from 40 s to 4 s on `gemma4:12b` and from 31 s to 2 s on `qwen3.5:9b`. The effect on answer quality is not measured yet.
- 2026-11-13 — The digest reads 16 feeds chosen by the owner, more than the 5–10 first planned: about 320 posts a week (46 a day), 140 of them from TechCrunch AI. The list is a data file, `src/ai_workspace/digest/sources.toml`, so adding or dropping a source needs no code change.
- 2026-11-13 — Anthropic, xAI (Grok) and Glasshand are wanted but publish no feed, so they are not sources for now. Their news arrives through the news sites. Reading their web pages directly is a possible later addition.
- 2026-11-14 — Articles are stored in one SQLite file, `data/news.db`, and an article's web address is its identity. Saving the same address twice does nothing, which is how duplicates are skipped.
- 2026-11-14 — Feeds are read with Python's standard library, not a feed package. The 16 feeds use two formats, RSS and Atom, and both parse in about 60 lines. Downloads go through an opener that speaks only HTTPS, and the XML parser bundled with Python 3.14 (expat 2.9) rejects the known XML attacks.
- 2026-11-14 — The fetch reads the 16 sources one after another and downloads every feed on every run. A full run takes 7 to 9 seconds, so running them in parallel or skipping unchanged feeds would gain nothing yet.
- 2026-11-14 — Summaries live in their own table, one row per article and model. The same article can be summarized by both models for the comparison, and a second run never repeats work.
- 2026-11-14 — Only posts from the last two days are summarized. That covers one missed day without touching the 2,600 older posts in the database.
- 2026-11-14 — Posts with under 500 characters of text are not sent to the model. A teaser is already a summary, and 33 of the 60 posts from the last two days are teasers or titles only.
- 2026-11-14 — The model reads at most the first 6,000 characters of a post, about 1,650 tokens. Measured on `qwen3.5:9b` with one long post: reading costs about 4.4 seconds per 1,000 tokens and writing the summary about 6 seconds. Sending 8,000 characters took 17 s and sending all 36,000 took 46 s, and both summaries led with the same story.
- 2026-11-14 — The digest will always link to the original post. On the first real run (20 summaries in 120 s) a check of every name and number against the source found none invented, but a close read of three summaries found one that got a pricing detail wrong. A summary is a pointer to the article, not a replacement for it.
- 2026-11-14 — SQLite stays the database for every phase while the project runs on one Mac for one person. It needs no server, the data has a fixed shape that fits tables, and the volumes are small: about 11,000 posts a year. The move to PostgreSQL with `pgvector` happens only if more than one person uses the project at once, a public live demo is added, or vector search gets measurably slow. MongoDB and MySQL were considered and set aside: MongoDB is built for data without a fixed shape, and MySQL costs the same setup as PostgreSQL with weaker vector search.
- 2026-11-14 — Each post goes into exactly one day's digest, recorded in the database. A missed day is caught up on the next run, nothing is shown twice, and rebuilding the same day gives the same file. The digest is a Markdown file in `data/digests/`, grouped by source in the order of `sources.toml`.
