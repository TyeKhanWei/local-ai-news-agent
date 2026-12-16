"""What a tool is for the agent: a name, what it does, what it takes, and the code that runs it."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Tool:
    """One thing the agent can do. Its arguments are named text values."""

    name: str
    description: str
    arguments: dict[str, str]  # each argument's name and what it means
    run: Callable[..., str]


def schema(tool: Tool) -> dict[str, Any]:
    """Describe a tool in the format the model's API expects."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": {
                "type": "object",
                "properties": {
                    name: {"type": "string", "description": meaning}
                    for name, meaning in tool.arguments.items()
                },
                "required": list(tool.arguments),
            },
        },
    }


def call(tools: dict[str, Tool], name: str, arguments: str) -> str:
    """Run the tool the model asked for and return its result as text.

    The request is model output, so it is untrusted: only a tool in the list can run,
    only with exactly its own text arguments. Anything else becomes an error message
    for the model, not an exception, so the model can correct itself.
    """
    tool = tools.get(name)
    if tool is None:
        return f"Error: there is no tool called {name!r}."
    try:
        values = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return "Error: the arguments are not valid JSON."
    if (
        not isinstance(values, dict)
        or set(values) != set(tool.arguments)
        or not all(isinstance(value, str) for value in values.values())
    ):
        return f"Error: {name} takes exactly these text arguments: {', '.join(tool.arguments) or 'none'}."
    return tool.run(**values)
