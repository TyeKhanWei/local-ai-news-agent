"""Build the command that fine-tunes the student with LoRA, using mlx-lm on this Mac."""

from ai_workspace.core import config


def lora_command(steps: int) -> list[str]:
    """Return the mlx_lm.lora command that trains adapters on the examples in FINETUNE_DIR."""
    return [
        "mlx_lm.lora",
        "--model", config.STUDENT_WEIGHTS,
        "--train",
        "--data", str(config.FINETUNE_DIR),
        # Learn only from the teacher's reply; the prompt is given, not something to copy.
        "--mask-prompt",
        "--iters", str(steps),
        "--batch-size", str(config.LORA_BATCH_SIZE),
        "--learning-rate", str(config.LORA_LEARNING_RATE),
        # Re-compute some in-between results instead of keeping them, to fit in memory.
        "--grad-checkpoint",
        "--adapter-path", str(config.FINETUNE_DIR / "adapters"),
        # A checkpoint every 50 steps, so a stopped run loses little.
        "--save-every", "50",
        "--steps-per-eval", "50",
        "--seed", "0",
    ]  # fmt: skip
