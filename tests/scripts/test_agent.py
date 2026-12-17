import runpy
import sys
from pathlib import Path

from ai_workspace.agent import loop, memory
from ai_workspace.core import config, llm

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "agent.py")


def test_the_agent_answers_with_a_tool_and_remembers_the_chat(
    monkeypatch, tmp_path, capsys
):
    replies = iter(
        [
            {
                "role": "assistant",
                "tool_calls": [
                    {"id": "1", "function": {"name": "stock_report", "arguments": "{}"}}
                ],
            },
            {"role": "assistant", "content": "Nvidia fell 3% (stock_report)."},
        ]
    )
    seen_tools = []

    def fake_chat(messages, tools):
        seen_tools.append(sorted(t["function"]["name"] for t in tools))
        if messages[-1]["role"] == "tool":
            assert messages[-1]["content"] == "No stock report has been written yet."
        return next(replies)

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(loop, "chat_with_tools", fake_chat)
    monkeypatch.setattr(memory, "embed", lambda texts: [[1.0, 0.0] for _ in texts])
    unloaded = []
    monkeypatch.setattr(llm, "unload", lambda model=None: unloaded.append(model))
    monkeypatch.setattr(sys, "argv", ["agent.py", "How is Nvidia doing?"])

    runpy.run_path(SCRIPT, run_name="__main__")

    out = capsys.readouterr().out
    assert "Nvidia fell 3% (stock_report)." in out
    assert "Tools used: stock_report" in out
    assert seen_tools[0] == [
        "save_note",
        "search_news",
        "stock_report",
        "todays_digest",
    ]
    # Saving the memory embeds after the chat, so both models are freed at the end.
    assert set(unloaded[-2:]) == {None, config.EMBED_MODEL}


def test_a_second_chat_is_reminded_of_the_first(monkeypatch, tmp_path, capsys):
    prompts = []

    def fake_chat(messages, _tools):
        prompts.append(messages[0]["content"])
        return {"role": "assistant", "content": f"Answer {len(prompts)}."}

    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "news.db")
    monkeypatch.setattr(loop, "chat_with_tools", fake_chat)
    monkeypatch.setattr(memory, "embed", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "unload", lambda _model=None: None)
    for question in ("First question", "Second question"):
        monkeypatch.setattr(sys, "argv", ["agent.py", question])
        runpy.run_path(SCRIPT, run_name="__main__")

    assert "Earlier chats" not in prompts[0]
    assert "asked 'First question' and answered 'Answer 1.'" in prompts[1]
    capsys.readouterr()
