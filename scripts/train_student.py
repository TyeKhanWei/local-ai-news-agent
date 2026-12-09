"""Fine-tune the student model on the teacher's topic labels with LoRA.

Usage: uv run scripts/train_student.py [steps]
Run scripts/make_dataset.py first. Leave out steps for the full run (LORA_STEPS);
a small number such as 10 checks that everything works in a minute.
Run it with the Mac plugged in, and with no Ollama model loaded, so memory is free.
"""

import subprocess
import sys

from ai_workspace.core import config
from ai_workspace.finetune.training import lora_command

steps = int(sys.argv[1]) if len(sys.argv) > 1 else config.LORA_STEPS
# The command is built from config, never from outside text, and runs without a shell.
subprocess.run(lora_command(steps), check=True)  # noqa: S603
print(f"Adapters saved in {config.FINETUNE_DIR / 'adapters'}")
