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
