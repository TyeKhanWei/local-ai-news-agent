"""Settings. Every setting is defined here and read from here."""

from pathlib import Path

# The data folder sits in the project folder, next to src/. It is kept out of Git.
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
DATABASE_PATH = DATA_DIR / "news.db"
DIGEST_DIR = DATA_DIR / "digests"

OLLAMA_HOST = "localhost:11434"
MODEL = "qwen3.5:9b"
REASONING_EFFORT = "none"  # "none" skips the model's thinking step before it answers
REQUEST_TIMEOUT_SECONDS = 300  # a local model can take minutes on a long answer

FEED_TIMEOUT_SECONDS = 30
FEED_MAX_BYTES = 10_000_000
FEED_USER_AGENT = "Mozilla/5.0 (compatible; feed-reader/0.1)"

# Only posts this recent are summarized and put into a digest.
RECENT_DAYS = 2
# A shorter text is a teaser: it is shown as it is, without the model.
SUMMARY_MIN_CHARS = 500
# About 1,650 tokens, well inside the 4,096 the model reads at once.
SUMMARY_MAX_CHARS = 6000
