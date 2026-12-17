# Guide: the news digest and Kopi (Phases 1 and 1.5)

Every morning the digest collects AI news from 16 sources, has local models label, summarize and rank the posts, and posts it to Discord. Kopi is the Discord bot you ask questions.

## Run it every morning

```bash
scripts/schedule.sh on
```

This asks macOS to start `scripts/run_daily.py` at the top of every hour while the Mac is awake, and once more when it wakes if an hour was missed. The runner works on its first start at or after 8:00 (`DIGEST_EARLIEST_HOUR`) and does nothing for the rest of the day, so the Mac does not have to stay on.

It runs, in order:

1. the digest steps below, from fetch to send;
2. unloading the chat model, then indexing the new articles for search by meaning, so Kopi can find today's news;
3. the stock report, posted to the same channel ([stock guide](stocks.md)).

The digest and the stock report each keep their own record of being sent. If the report fails, the next hour tries only the report. `scripts/schedule.sh off` turns the schedule off, and `scripts/schedule.sh status` says whether it is on. The log is `data/logs/daily.log`.

## The steps, one by one

Each step is a script you can also run by hand, in this order. Every result is saved, so running a step again does no work twice.

```bash
uv run scripts/fetch_news.py
```

Reads every source in `src/ai_workspace/digest/sources.toml` and saves the posts it has not seen before in `data/news.db`.

```bash
uv run scripts/label_topics.py
```

Gives each post from the last two days one topic: models, tools, research, business or engineering. The model is `TOPIC_MODEL`, the small model fine-tuned in Phase 4 ([guide](fine-tuning.md)). It is unloaded right after, so it is never in memory with the chat model.

```bash
uv run scripts/summarize_news.py
```

Has the chat model (`qwen3.5:9b`) write a two-sentence summary of each post from the last two days that has enough text to need one.

```bash
uv run scripts/brief_digest.py
```

Has the model pick the day's five most important stories, one per event, and write a three-sentence overview. If the overview runs past 60 words, the code keeps only the whole sentences that fit.

```bash
uv run scripts/build_digest.py
```

Lays out the digest as Discord messages and saves them in `data/digests/`: the overview first, then the top stories as cards (each in a message of its own), then every other post as one line under its topic, such as 🚀 New models or 🔬 Research. Each post appears in one day's digest only.

```bash
uv run scripts/send_digest.py
```

Sends the digest to the Discord channel behind `DISCORD_WEBHOOK_URL` in `.env` (copy `.env.example` to `.env` and paste the address there). A digest is sent only once. Each message is recorded as soon as Discord accepts it, so if a send stops halfway (a timeout, no internet), the next run posts only the rest.

## Chat with Kopi

```bash
uv run scripts/chat_bot.py
```

This connects Kopi and keeps it running until you press Ctrl+C. Mention it in your server with a question, such as `@Kopi what happened with Nvidia this week?`.

- **How it answers.** Since 17 Dec 2026 Kopi answers with the personal agent ([guide](agent.md)). It can read today's digest, search every saved article by meaning, read the stock report and save a note, and it remembers past chats.
- **What a reply shows.** When it searched the news, the articles behind the answer are listed underneath, numbered as the search cited them. The last line says which tools it used. An answer takes about 10–40 seconds.
- **Resending a digest.** Ask it to resend the news and it posts a saved digest again, without the model: the newest one, or the day you name (today, yesterday, a weekday, or a date like 18 Nov, 18/11 or 2026-11-18).
- **Who it answers.** Only the person who created it on the [Discord developer site](https://discord.com/developers/applications), and only messages that mention it.
- **Setup.** It needs the bot's token in `.env` as `DISCORD_BOT_TOKEN`. On its first start it prints the link that adds it to a server.

To keep Kopi running in the background instead:

```bash
scripts/kopi.sh on
```

This asks macOS to start Kopi now and every time you log in, and to restart it 30 seconds after it stops for any reason. `scripts/kopi.sh off` stops it, and `scripts/kopi.sh status` says whether it is on. After a code change, restart it with `scripts/kopi.sh off` and `on`. Its log is `~/Library/Logs/ai-workspace/kopi.log`. Waiting for a question, Kopi uses about 80 MB; the chat model takes about 8 GB while it answers and is unloaded after five quiet minutes.

## Numbers so far

- Sent every day since 14 Nov 2026.
- 30 Nov 2026: a send timed out halfway and part of the digest was posted twice; since then each message is recorded as it is accepted.
- 17 Dec 2026: the fine-tuned topic model labelled 28 new posts in 4 seconds.

## Read more

- [decisions.md](../decisions.md), section "News digest and Kopi": why each part works the way it does.
