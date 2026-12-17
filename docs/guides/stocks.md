# Guide: the stock report (Phase 5)

A daily report on a watchlist: every number calculated by code, a short summary of each company's headlines by the local model, and the headlines' mood by a small sentiment model. It is research, not advice, and says so.

## The watchlist

`WATCHLIST` in `src/ai_workspace/core/config.py`: five AI-related companies (Nvidia, Microsoft, Alphabet, AMD and TSMC). Change it there.

## Run it

The daily run does all of this after the digest ([digest guide](digest-and-kopi.md)). By hand, in order:

```bash
uv run scripts/fetch_prices.py
```

Downloads two years of daily closing prices for each company from Yahoo Finance's chart data, and prints the latest close and how it moved. The source is free and needs no key, but it is unofficial, so it is read once a day. Yahoo fills in a day's close some hours after the market shuts, so a morning report shows the close of one or two days before; the report says which day.

```bash
uv run scripts/fetch_stock_news.py
```

Reads a week of headlines per company from a Google News search feed, with the same feed reader the digest uses, and saves the new ones. Google News allows its feeds for personal feed readers only.

```bash
uv run scripts/stock_report.py
```

Writes the day's report to `data/reports/`, as Markdown (`DATE-stocks.md`) and as Discord messages (`DATE-stocks.json`):

- a table of figures: the close, the day, week, month and year change, and how far below the year's high it is;
- for each company, a two- or three-sentence summary of its headlines by `qwen3.5:9b`, which is told not to advise or guess prices;
- the headline mood: how many of the week's headlines the sentiment model calls positive, negative and neutral.

```bash
uv run scripts/send_stock_report.py
```

Posts the report to Discord, once. The figures go first in a code block, because Discord draws no tables, then one message per company. If a send stops halfway, the next run posts only the rest.

## The sentiment model

```bash
uv run scripts/train_sentiment.py
```

The teacher, `gemma4:12b`, says whether each headline is good, bad or neither for the company's shareholders, and each title is embedded with `embeddinggemma-2:270m`. The model is plain Python: one average vector per sentiment, and a headline gets the sentiment whose average is closest in meaning. It learns from the training part of the headlines (split by web address, as in Phase 4) and is scored on the test part. Only new headlines are labelled, so later runs are quick.

## Numbers so far

- 16 Dec 2026: 520 headlines, labelled by the teacher in about 10 minutes (187 negative, 168 neutral, 165 positive).
- Trained on 411, the sentiment model agrees with the teacher on 67 of 109 test headlines (61%), against 39% for always saying negative.
- The whole report takes about 36–42 seconds; the first scheduled one, on 17 Dec, posted 6 messages.

## Read more

- [decisions.md](../decisions.md), section "Stock report": why these data sources, and why nearest-average sentiment.
