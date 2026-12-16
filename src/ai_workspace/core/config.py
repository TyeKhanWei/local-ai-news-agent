"""Settings. Every setting is defined here and read from here."""

from pathlib import Path


def read_env_file(path: Path) -> dict[str, str]:
    """Read NAME=value lines from a .env file. Secrets live there, outside Git."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    pairs = (
        line.split("=", 1)
        for line in lines
        if "=" in line and not line.lstrip().startswith("#")
    )
    return {name.strip(): value.strip() for name, value in pairs}


PROJECT_DIR = Path(__file__).resolve().parents[3]

# The data folder sits in the project folder, next to src/. It is kept out of Git.
DATA_DIR = PROJECT_DIR / "data"
DATABASE_PATH = DATA_DIR / "news.db"
EVALS_DIR = PROJECT_DIR / "evals"
DIGEST_DIR = DATA_DIR / "digests"
FINETUNE_DIR = DATA_DIR / "finetune"  # training examples and the trained adapters

OLLAMA_HOST = "localhost:11434"
MODEL = "qwen3.5:9b"
# The model that turns text into numbers for searching by meaning (Apache 2.0, 378 MB).
EMBED_MODEL = "embeddinggemma-2:270m"
# Phase 4: the bigger model whose topic labels a small model learns to copy, the posts
# it labels (all since topics were first labelled), and the share kept apart for testing.
TEACHER_MODEL = "gemma4:12b"
TEACHER_SINCE = "2026-11-17T00:00:00+00:00"
TEST_SHARE = 0.2
VALID_SHARE = 0.1  # watched during training to catch over-learning
# The small model that learns to label topics like the teacher.
STUDENT_MODEL = "qwen3.5:0.8b"
# The same student as Hugging Face weights, which MLX fine-tunes on this Mac.
STUDENT_WEIGHTS = "Qwen/Qwen3.5-0.8B"
# LoRA training: 660 steps of 2 examples is three passes over the 440 training examples.
# One pass at mlx-lm's default rate (1e-5) under-learned: the student then matched the
# teacher on only 80% of its own training posts. Three passes at 1e-4 collapsed: it
# answered business to every post. So the third run tries 3e-5.
LORA_STEPS = 660
LORA_LEARNING_RATE = 3e-5
# A batch of 4 ran out of GPU memory on the 16 GB Mac; 2 fits with gradient checkpointing.
LORA_BATCH_SIZE = 2
# The fine-tuned student as an Ollama model, stored at the same 8-bit format as Ollama's
# own qwen3.5:0.8b, so the two compare fairly.
# The third training run; the first two are kept in Ollama as qwen3.5-0.8b-topics and -topics2.
TUNED_STUDENT_MODEL = "qwen3.5-0.8b-topics3"
TUNED_STUDENT_QUANTIZE = "mxfp8"
# The model that gives each post its topic in the digest. The third fine-tuned student agrees
# with the teacher on 198 of 234 posts it never trained on (qwen3.5:9b: 199), and labels a post
# in 0.04 s with 3.4 GB loaded (the 9b: 0.86 s, 12.5 GB).
TOPIC_MODEL = TUNED_STUDENT_MODEL
REASONING_EFFORT = "none"  # "none" skips the model's thinking step before it answers
REQUEST_TIMEOUT_SECONDS = 300  # a local model can take minutes on a long answer

WEB_TIMEOUT_SECONDS = 30
WEB_MAX_BYTES = 10_000_000
WEB_USER_AGENT = "Mozilla/5.0 (compatible; feed-reader/0.1)"

# Only posts this recent are summarized and put into a digest.
RECENT_DAYS = 2
# A shorter text is a teaser: it is shown as it is, without the model.
SUMMARY_MIN_CHARS = 500
# About 1,650 tokens, well inside the 4,096 the model reads at once.
SUMMARY_MAX_CHARS = 6000
# Characters of a post the model reads to pick its topic. The opening says what a post is about.
TOPIC_MAX_CHARS = 1500
# How many stories the model picks as the day's most important.
TOP_STORIES = 5
# Longest overview in words. The model counts words badly, so the code trims to this.
OVERVIEW_WORDS = 60
# How far back Kopi looks for the story a question is about.
CHAT_DAYS = 7
# Articles are searched in pieces of this many words; each piece repeats the end of
# the one before, so a fact cut at a boundary is still whole in one piece.
CHUNK_WORDS = 150
CHUNK_OVERLAP_WORDS = 30
# How many of the closest chunks a search returns. From 5 to 15 the answers scored about
# 18/24 on average over repeated runs; 8 finds a right source for 17/19 questions (5
# finds 16) and keeps the prompt short. See scripts/sweep_seats.py.
TOP_CHUNKS = 8

# The secret address of the Discord webhook that receives the digest, from .env.
DISCORD_WEBHOOK_URL = read_env_file(PROJECT_DIR / ".env").get("DISCORD_WEBHOOK_URL", "")
# The secret token of the Discord bot that answers questions, from .env.
DISCORD_BOT_TOKEN = read_env_file(PROJECT_DIR / ".env").get("DISCORD_BOT_TOKEN", "")
# The wait between two messages, which keeps the sender inside Discord's rate limit.
DISCORD_PAUSE_SECONDS = 1
# The automatic run sends the day's digest on its first start at or after this hour.
DIGEST_EARLIEST_HOUR = 8

# Phase 5: the stock research helper. The watchlist is AI-related companies, by ticker
# and by the name the news uses. Change it here; nothing else needs to know.
WATCHLIST = {
    "NVDA": "Nvidia",
    "MSFT": "Microsoft",
    "GOOGL": "Alphabet",
    "AMD": "AMD",
    "TSM": "TSMC",
}
# Daily closing prices come from Yahoo Finance's chart data: free and without a key, but
# unofficial, so it is read once a day per stock and may change without notice. Two years,
# because a year of changes needs one close more than the 251 trading days of "1y".
PRICE_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=2y&interval=1d"
)
# Headlines come from a Google News search feed, which allows personal feed-reader use.
STOCK_NEWS_URL = "https://news.google.com/rss/search?q=%22{name}%22+stock+when:7d&hl=en-US&gl=US&ceid=US:en"
STOCK_NEWS_DAYS = 7
# How many of a stock's newest headlines the model reads for its summary.
STOCK_HEADLINES = 12
REPORTS_DIR = DATA_DIR / "reports"

# Phase 6: the personal agent. A question may take this many rounds of tool use at most,
# so a model that keeps asking for tools cannot loop for ever.
AGENT_MAX_STEPS = 5
# How many past chats closest in meaning to a new question the agent is reminded of.
AGENT_MEMORIES = 3
# The only folder the agent may write to.
AGENT_NOTES_DIR = DATA_DIR / "agent" / "notes"
