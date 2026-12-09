import json
import runpy
import subprocess
from pathlib import Path

import huggingface_hub
import mlx.core as mx

from ai_workspace.core import config

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "export_student.py")
LAYER = "layers.0.mlp.up_proj"


def test_the_merged_weights_and_the_config_go_to_one_folder_that_ollama_imports(
    monkeypatch, tmp_path
):
    source = tmp_path / "source"
    source.mkdir()
    (source / "config.json").write_text("{}")
    weight = mx.zeros((2, 3))
    mx.save_safetensors(
        str(source / "model.safetensors"),
        {f"model.language_model.{LAYER}.weight": weight},
    )
    adapters = tmp_path / "finetune" / "adapters"
    adapters.mkdir(parents=True)
    (adapters / "adapter_config.json").write_text(
        json.dumps({"lora_parameters": {"scale": 20.0}})
    )
    mx.save_safetensors(
        str(adapters / "adapters.safetensors"),
        {
            f"language_model.model.{LAYER}.lora_a": mx.ones((3, 1)),
            f"language_model.model.{LAYER}.lora_b": mx.ones((1, 2)),
        },
    )
    commands = []
    monkeypatch.setattr(config, "FINETUNE_DIR", tmp_path / "finetune")
    monkeypatch.setattr(
        huggingface_hub, "snapshot_download", lambda *_a, **_k: str(source)
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda command, **options: commands.append((command, options)),
    )

    runpy.run_path(SCRIPT, run_name="__main__")

    target = tmp_path / "finetune" / config.TUNED_STUDENT_MODEL
    merged = mx.load(str(target / "model.safetensors"))
    assert isinstance(merged, dict)
    assert mx.array_equal(
        merged[f"model.language_model.{LAYER}.weight"], 20 * mx.ones((2, 3))
    )
    assert (target / "config.json").exists()
    assert (target / "Modelfile").read_text() == "FROM .\n"
    [(command, options)] = commands
    assert command[:3] == ["ollama", "create", config.TUNED_STUDENT_MODEL]
    assert options["cwd"] == target
