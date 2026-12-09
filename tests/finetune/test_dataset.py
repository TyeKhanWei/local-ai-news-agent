import json

from ai_workspace.finetune.dataset import chat_example, write_examples


def test_an_example_is_the_prompt_then_the_teachers_topic():
    assert chat_example("Pick a topic: ...", "models") == {
        "messages": [
            {"role": "user", "content": "Pick a topic: ..."},
            {"role": "assistant", "content": "models"},
        ]
    }


def test_examples_are_written_one_json_object_per_line(tmp_path):
    examples = [chat_example("a", "tools"), chat_example("b", "research")]

    write_examples(tmp_path / "train.jsonl", examples)

    lines = (tmp_path / "train.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == examples
