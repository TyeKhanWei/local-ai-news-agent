"""The only code in the project that talks to a model."""

import json
import urllib.request

from ai_workspace.core import config


def chat(prompt: str) -> str:
    """Send one message to the local model and return its reply."""
    body = {
        "model": config.MODEL,
        "reasoning_effort": config.REASONING_EFFORT,
        "messages": [{"role": "user", "content": prompt}],
    }
    with urllib.request.urlopen(
        urllib.request.Request(
            f"http://{config.OLLAMA_HOST}/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        ),
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    ) as response:
        reply = json.load(response)
    return reply["choices"][0]["message"]["content"]


def unload() -> None:
    """Ask Ollama to drop the model from memory now, instead of after its usual five minutes."""
    body = {"model": config.MODEL, "keep_alive": 0}
    urllib.request.urlopen(
        urllib.request.Request(
            f"http://{config.OLLAMA_HOST}/api/generate",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        ),
        timeout=config.WEB_TIMEOUT_SECONDS,
    ).close()


def embed(texts: list[str]) -> list[list[float]]:
    """Turn each text into a list of numbers that captures its meaning, all in one request."""
    body = {"model": config.EMBED_MODEL, "input": texts}
    with urllib.request.urlopen(
        urllib.request.Request(
            f"http://{config.OLLAMA_HOST}/api/embed",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        ),
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    ) as response:
        return json.load(response)["embeddings"]
