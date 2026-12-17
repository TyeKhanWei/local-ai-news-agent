# Guide: the personal agent (Phase 6)

An agent is a model that can ask the program to run tools and then answers from what they returned. This one is a loop of plain Python, and Kopi answers with it in Discord.

## Ask it

```bash
uv run scripts/agent.py "How did Nvidia's stock do this week, and what does the news say about why?"
```

Or mention Kopi in Discord ([digest and Kopi guide](digest-and-kopi.md)).

## How it works

1. The three past chats closest in meaning to the question are put in the prompt (its memory).
2. The model (`qwen3.5:9b`) may ask for a tool. The code runs it and hands back the result.
3. This repeats until the model answers, at most `AGENT_MAX_STEPS` (5) rounds.
4. The question and answer are embedded together and saved, so later chats can recall them.

The loop is `src/ai_workspace/agent/loop.py`. The tools are wired in `src/ai_workspace/assistant.py`, which both the terminal script and Kopi use.

## Its tools

| Tool | What it does |
|---|---|
| `todays_digest` | Reads the newest saved digest |
| `search_news` | Searches every saved article by meaning and answers with sources ([RAG guide](rag.md)) |
| `stock_report` | Reads the newest stock report ([stock guide](stocks.md)) |
| `save_note` | Saves a note in `data/agent/notes` |

## What a reply shows

- **The answer**, in a few sentences.
- **Sources:** when it searched the news, the code puts that search's source links under the answer, so they never depend on the model copying them.
- **Tools used:** the last line, written by the code from what actually ran. The model is told not to name tools, because once it named one it had not used.

## Its limits

- It can write only in `data/agent/notes`, and a note's title is cut to letters, digits and dashes, so no title can reach another folder.
- It has no shell, no file reading, no email and no passwords, so it needs no account of its own.
- A tool request is model output, so only a listed tool runs, with exactly its own text arguments. Anything else goes back to the model as an error message.

## Numbers so far

- 16 Dec 2026: right tools for all three first questions, in 19–38 seconds (stock report; digest and a note; memory alone).
- 17 Dec 2026: first answer in Discord in 21 seconds, with the right figures from the stock report.

## Read more

- [The system write-up](../write-ups/system.md): how the agent ties the other tools together.
- [decisions.md](../decisions.md), section "Personal agent": why a plain loop, why no sub-agent, why no account.
