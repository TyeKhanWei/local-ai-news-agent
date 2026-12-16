from ai_workspace.agent import memory


def test_past_chats_are_recalled_closest_in_meaning_first(monkeypatch, database):
    meanings = {"chips": [1.0, 0.0], "weather": [0.0, 1.0]}

    def fake_embed(texts):
        return [meanings["chips" if "chip" in t.lower() else "weather"] for t in texts]

    monkeypatch.setattr(memory, "embed", fake_embed)
    monkeypatch.setattr(memory.config, "AGENT_MEMORIES", 1)
    memory.remember(database, "Is it raining?", "No idea, I read news.")
    memory.remember(database, "Who makes AI chips?", "Nvidia and AMD.")

    [closest] = memory.recall(database, "Tell me about chip makers")

    assert "'Who makes AI chips?' and answered 'Nvidia and AMD.'" in closest


def test_no_memories_means_nothing_to_recall(monkeypatch, database):
    monkeypatch.setattr(memory, "embed", lambda _texts: 1 / 0)

    assert memory.recall(database, "Anything?") == []
