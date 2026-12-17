# Documentation

Start with the [README](../README.md) for what the workspace does and how to set it up.

## Guides

How to run each tool: the commands in order, their settings, the files they write and the numbers so far.

| Guide | Covers |
|---|---|
| [The news digest and Kopi](guides/digest-and-kopi.md) | Phases 1 and 1.5: the morning run, each digest step, the Discord bot |
| [Asking the news by meaning (RAG)](guides/rag.md) | Phase 3: the index, how an answer is made, the exam and its scores |
| [Teaching a small model](guides/fine-tuning.md) | Phase 4: teacher labels, training data, LoRA training, export, scoring |
| [The stock report](guides/stocks.md) | Phase 5: prices, headlines, the report, the sentiment model |
| [The personal agent](guides/agent.md) | Phase 6: the loop, its tools, its memory and its limits |

## Write-ups

What each phase set out to do, what was measured, what did not work and what it taught.

| Write-up | About |
|---|---|
| [How the whole system fits together](write-ups/system.md) | The picture of every layer, the four ideas behind it, and its limits |
| [RAG in plain Python on a laptop](write-ups/rag.md) | Phase 3: from 14/24 with title matching to 18/24 with search by meaning |
| [Teaching a small model topic labels](write-ups/fine-tuning.md) | Phase 4: three training runs, one collapse, and a 0.8B model that matches a 9B one |

## Decisions

[decisions.md](decisions.md) holds every design choice as one dated line with its reason, grouped by area.

## Where else to look

- [ROADMAP.md](../ROADMAP.md): the plan, what is done and where work stopped.
- [`evals/`](../evals/): the test questions and every recorded score, with its model and settings.
- [CLAUDE.md](../CLAUDE.md): the rules this project is built by, written for AI assistants but readable by anyone.
