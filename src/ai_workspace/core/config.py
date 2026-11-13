"""Settings. Every setting is defined here and read from here."""

OLLAMA_HOST = "localhost:11434"
MODEL = "qwen3.5:9b"
REASONING_EFFORT = "none"  # "none" skips the model's thinking step before it answers
REQUEST_TIMEOUT_SECONDS = 300  # a local model can take minutes on a long answer
