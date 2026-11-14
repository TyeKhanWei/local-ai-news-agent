"""Settings. Every setting is defined here and read from here."""

from pathlib import Path

DATABASE_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "news.db"
)  # data/ in the project folder

OLLAMA_HOST = "localhost:11434"
MODEL = "qwen3.5:9b"
REASONING_EFFORT = "none"  # "none" skips the model's thinking step before it answers
REQUEST_TIMEOUT_SECONDS = 300  # a local model can take minutes on a long answer

FEED_TIMEOUT_SECONDS = 30
FEED_MAX_BYTES = 10_000_000
FEED_USER_AGENT = "Mozilla/5.0 (compatible; feed-reader/0.1)"

SUMMARY_WINDOW_DAYS = 2  # posts older than this are never summarized
SUMMARY_MIN_CHARS = 500  # a shorter text is a teaser, shown as it is without the model
SUMMARY_MAX_CHARS = (
    6000  # about 1,650 tokens, well inside the 4,096 the model reads at once
)
