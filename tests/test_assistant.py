from datetime import UTC, datetime

from ai_workspace import assistant
from ai_workspace.agent import loop, memory
from ai_workspace.core import config, llm

UNTIL = datetime(2026, 12, 17, 1, 0, tzinfo=UTC)


def test_the_tools_read_the_digest_and_the_stock_report(
    monkeypatch, tmp_path, database
):
    monkeypatch.setattr(config, "DIGEST_DIR", tmp_path / "digests")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    by_name = {tool.name: tool for tool in assistant.tools(database, UNTIL, [])}

    assert sorted(by_name) == [
        "save_note",
        "search_news",
        "stock_report",
        "todays_digest",
    ]
    assert by_name["todays_digest"].run() == "No digest has been saved yet."
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "2026-12-17-stocks.md").write_text("NVDA fell.")
    assert by_name["stock_report"].run() == "NVDA fell."


def test_an_answer_names_its_tools_and_is_remembered(monkeypatch, database):
    replies = iter(
        [
            {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "todays_digest", "arguments": "{}"}}]},
            {"role": "assistant", "content": "Nothing yet."},
        ]
    )  # fmt: skip
    unloaded = []
    monkeypatch.setattr(
        loop, "chat_with_tools", lambda _messages, _tools: next(replies)
    )
    monkeypatch.setattr(memory, "embed", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "unload", lambda model=None: unloaded.append(model))

    reply = assistant.answer("Any news?", database, UNTIL)

    assert reply == "Nothing yet.\n-# Tools used: todays_digest"
    assert unloaded == [
        config.EMBED_MODEL,
        config.EMBED_MODEL,
    ]  # after recall, after saving
    assert "'Any news?'" in memory.recall(database, "news")[0]


def test_the_news_searchs_source_links_are_shown_under_the_answer(
    monkeypatch, database
):
    link = "-# [1] From Meta newsroom: [Muse in India](<https://e.com/muse>)"
    search = '{"question": "Muse"}'
    replies = iter(
        [
            {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "search_news", "arguments": search}}]},
            {"role": "assistant", "tool_calls": [{"id": "2", "function": {"name": "search_news", "arguments": search}}]},
            {"role": "assistant", "content": "Muse is Meta's agent."},
        ]
    )  # fmt: skip
    monkeypatch.setattr(
        assistant,
        "news_answer",
        lambda _q, _db, _until: f"Muse is an agent [1].\n{link}",
    )
    monkeypatch.setattr(
        loop, "chat_with_tools", lambda _messages, _tools: next(replies)
    )
    monkeypatch.setattr(memory, "embed", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "unload", lambda _model=None: None)

    reply = assistant.answer("What is Muse?", database, UNTIL)

    assert (
        reply
        == f"Muse is Meta's agent.\n{link}\n-# Tools used: search_news, search_news"
    )
