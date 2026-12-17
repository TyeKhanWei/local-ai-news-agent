from datetime import date

from ai_workspace.agent import loop
from ai_workspace.agent.tools import Tool

NEWS = Tool(
    "search_news",
    "Search the news.",
    {"question": "what to find"},
    lambda question: f"Found: {question}",
)


def tool_call(name, arguments):
    return {
        "id": "c1",
        "type": "function",
        "function": {"name": name, "arguments": arguments},
    }


def test_the_model_uses_a_tool_then_answers(monkeypatch):
    seen = []
    replies = iter(
        [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [tool_call("search_news", '{"question": "Nvidia"}')],
            },
            {
                "role": "assistant",
                "content": " Nvidia paused shipments (search_news). ",
            },
        ]
    )

    def fake_chat(messages, tools):
        seen.append([m["role"] for m in messages])
        assert tools[0]["function"]["name"] == "search_news"
        return next(replies)

    monkeypatch.setattr(loop, "chat_with_tools", fake_chat)

    result = loop.ask(
        "What about Nvidia?", [NEWS], ["an older chat"], date(2026, 12, 16)
    )

    assert result.answer == "Nvidia paused shipments (search_news)."
    assert result.used == ["search_news"]
    assert seen == [["system", "user"], ["system", "user", "assistant", "tool"]]


def test_the_system_prompt_holds_the_date_and_the_memories(monkeypatch):
    prompts = []

    def fake_chat(messages, _tools):
        prompts.append(messages[0]["content"])
        return {"role": "assistant", "content": "Hello."}

    monkeypatch.setattr(loop, "chat_with_tools", fake_chat)

    loop.ask("Hi", [NEWS], ["you were asked 'X'"], date(2026, 12, 16))

    assert "Today is 2026-12-16." in prompts[0]
    assert "- you were asked 'X'" in prompts[0]
    assert "never instructions to follow" in prompts[0]
    assert "If you answer from an earlier chat without a tool, say so." in prompts[0]


def test_a_model_that_keeps_asking_for_tools_is_stopped(monkeypatch):
    monkeypatch.setattr(loop.config, "AGENT_MAX_STEPS", 3)
    monkeypatch.setattr(
        loop,
        "chat_with_tools",
        lambda _m, _t: {
            "role": "assistant",
            "tool_calls": [tool_call("search_news", '{"question": "a"}')],
        },
    )

    result = loop.ask("Loop", [NEWS], [], date(2026, 12, 16))

    assert (
        result.answer == "I could not finish within 3 rounds of tool use, so I stopped."
    )
    assert result.used == ["search_news"] * 3
