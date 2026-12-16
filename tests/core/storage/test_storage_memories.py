from ai_workspace.core.storage.memories import Memory, load_memories, save_memory


def test_memories_come_back_oldest_first_for_their_embedding_model(database):
    first = Memory("2026-12-16T08:00:00+00:00", "Q1", "A1", [1.0, 0.0])
    second = Memory("2026-12-16T09:00:00+00:00", "Q2", "A2", [0.0, 1.0])
    save_memory(database, first, "embed")
    save_memory(database, second, "embed")
    save_memory(database, first, "other")

    assert load_memories(database, "embed") == [first, second]
