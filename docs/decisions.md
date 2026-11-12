# Decisions

One dated line per decision, with the reason. Newest at the bottom.

- 2026-11-12 — Run models with Ollama. It serves an OpenAI-compatible API on localhost, so the code is not tied to one model or one runner.
- 2026-11-12 — Start with `qwen3.5:9b` and `gemma4:12b`. Both fit in 16 GB of memory. Published tests disagree on which is better, so a comparison on five real articles will decide.
- 2026-11-12 — One repository and one Python package with a shared `core/`. There is one environment to manage, and shared code has one home.
- 2026-11-12 — Python 3.14, managed by uv. It is the second-newest release, and the libraries planned for later phases (mlx, torch, numpy) publish builds for it.
- 2026-11-12 — ruff, vulture and pytest as project dependencies, run through `scripts/check.sh`. The versions are pinned in `uv.lock`, so a fresh clone gets the same checks.
- 2026-11-12 — The GitHub repository stays private for now. It is treated as public from the first commit, so it can be opened later without any cleanup.
