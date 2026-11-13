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
