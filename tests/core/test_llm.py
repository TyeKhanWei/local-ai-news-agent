import io
import json

from ai_workspace.core import config, llm


def test_chat_sends_the_prompt_and_returns_the_reply(monkeypatch):
    """chat() posts one user message to the model and returns the answer text.

    A fake stands in for the network call, so the test needs no running model.
    """
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["body"] = json.loads(request.data)
        sent["timeout"] = timeout
        reply = {"choices": [{"message": {"role": "assistant", "content": "144"}}]}
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)

    assert llm.chat("What is 12 times 12?") == "144"
    assert sent["url"] == f"http://{config.OLLAMA_HOST}/v1/chat/completions"
    assert sent["body"] == {
        "model": config.MODEL,
        "reasoning_effort": config.REASONING_EFFORT,
        "messages": [{"role": "user", "content": "What is 12 times 12?"}],
    }
    assert sent["timeout"] == config.REQUEST_TIMEOUT_SECONDS


def test_unload_asks_ollama_to_drop_the_model_now(monkeypatch):
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["body"] = json.loads(request.data)
        sent["timeout"] = timeout
        return io.BytesIO(b"{}")

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)

    llm.unload()

    assert sent["url"] == f"http://{config.OLLAMA_HOST}/api/generate"
    assert sent["body"] == {"model": config.MODEL, "keep_alive": 0}
    assert sent["timeout"] == config.WEB_TIMEOUT_SECONDS


def test_chat_and_unload_can_name_another_model(monkeypatch):
    models = []

    def fake_urlopen(request, **_options):
        models.append(json.loads(request.data)["model"])
        reply = {"choices": [{"message": {"role": "assistant", "content": "tools"}}]}
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)

    llm.chat("Which topic?", "small-model")
    llm.unload("small-model")

    assert models == ["small-model", "small-model"]


def test_chat_with_tools_sends_the_conversation_and_the_tools(monkeypatch):
    sent = {}
    message = {"role": "assistant", "content": "", "tool_calls": [{"id": "1"}]}

    def fake_urlopen(request, **_options):
        sent["body"] = json.loads(request.data)
        return io.BytesIO(json.dumps({"choices": [{"message": message}]}).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    tools = [{"type": "function", "function": {"name": "search_news"}}]

    assert llm.chat_with_tools([{"role": "user", "content": "Hi"}], tools) == message
    assert sent["body"]["tools"] == tools
    assert sent["body"]["model"] == config.MODEL


def test_embed_sends_all_texts_at_once_and_returns_one_vector_each(monkeypatch):
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["body"] = json.loads(request.data)
        sent["timeout"] = timeout
        return io.BytesIO(json.dumps({"embeddings": [[0.1, 0.2], [0.3, 0.4]]}).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)

    assert llm.embed(["first", "second"]) == [[0.1, 0.2], [0.3, 0.4]]
    assert sent["url"] == f"http://{config.OLLAMA_HOST}/api/embed"
    assert sent["body"] == {"model": config.EMBED_MODEL, "input": ["first", "second"]}
    assert sent["timeout"] == config.REQUEST_TIMEOUT_SECONDS
