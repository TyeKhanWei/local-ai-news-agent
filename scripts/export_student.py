"""Merge the trained adapters into the student's original weights and load the result into Ollama.

Usage: uv run scripts/export_student.py
Run scripts/train_student.py first. The merged copy goes to data/finetune/<model name>/,
and Ollama then serves it as TUNED_STUDENT_MODEL, like any other installed model.
"""

import json
import shutil
import subprocess
from pathlib import Path

import mlx.core as mx
from huggingface_hub import snapshot_download

from ai_workspace.core import config
from ai_workspace.finetune.merge import load_weights, merge_adapters

# Read from the download cache only: these are the weights the adapters were trained on.
source = Path(snapshot_download(config.STUDENT_WEIGHTS, local_files_only=True))
adapter_folder = config.FINETUNE_DIR / "adapters"
scale = json.loads((adapter_folder / "adapter_config.json").read_text())[
    "lora_parameters"
]["scale"]
target = config.FINETUNE_DIR / config.TUNED_STUDENT_MODEL
target.mkdir(exist_ok=True)

# The config, tokenizer and chat template stay as they are; only the weights change.
for path in source.iterdir():
    if path.suffix != ".safetensors":
        shutil.copy(path, target / path.name)
[weights_file] = source.glob("*.safetensors")
weights = load_weights(weights_file)
adapters = load_weights(adapter_folder / "adapters.safetensors")
merged = merge_adapters(weights, adapters, scale)
mx.save_safetensors(str(target / weights_file.name), merged, metadata={"format": "pt"})
print(f"Merged {len(adapters) // 2} adapters into {target}")

(target / "Modelfile").write_text("FROM .\n", encoding="utf-8")
command = ["ollama", "create", config.TUNED_STUDENT_MODEL]
command += ["--quantize", config.TUNED_STUDENT_QUANTIZE, "--file", "Modelfile"]
# The command is built from config, never from outside text, and runs without a shell.
subprocess.run(command, cwd=target, check=True)  # noqa: S603
