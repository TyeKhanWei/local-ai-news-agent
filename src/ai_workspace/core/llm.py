"""The only code in the project that talks to a model."""

import json
import urllib.request
from typing import Any

from ai_workspace.core import config


def chat(prompt: str, model: str | None = None) -> str:
    """Send one message to a local model (MODEL unless another is named) and return its reply."""
    body = {
        "model": model or config.MODEL,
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


def chat_with_tools(
    messages: list[dict[str, Any]], tools: list[dict[str, Any]]
) -> dict[str, Any]:
    """Send a conversation and the tools the model may ask for; return the model's message.

    The message has the reply in "content", or the tool calls it wants in "tool_calls".
    """
    body = {
        "model": config.MODEL,
        "reasoning_effort": config.REASONING_EFFORT,
        "messages": messages,
        "tools": tools,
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
    return reply["choices"][0]["message"]


def unload(model: str | None = None) -> None:
    """Ask Ollama to drop a model (MODEL unless another is named) from memory now.

    Without this, Ollama keeps a model loaded for five minutes after its last use.
    """
    body = {"model": model or config.MODEL, "keep_alive": 0}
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
