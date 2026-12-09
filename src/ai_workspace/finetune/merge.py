"""Add trained LoRA adapters into the original model weights, so the student runs without them."""

from pathlib import Path

import mlx.core as mx


def load_weights(path: Path) -> dict[str, mx.array]:
    """Return the named weights in a .safetensors file."""
    weights = mx.load(str(path))
    if not isinstance(weights, dict):
        raise ValueError(f"{path} holds no named weights")
    return weights


def merged_weight(
    weight: mx.array, lora_a: mx.array, lora_b: mx.array, scale: float
) -> mx.array:
    """Return the weight with the adapter's change added: the same sum mlx-lm's fuse makes."""
    change = (scale * lora_b.T) @ lora_a.T
    return weight + change.astype(weight.dtype)


def merge_adapters(
    weights: dict[str, mx.array], adapters: dict[str, mx.array], scale: float
) -> dict[str, mx.array]:
    """Return a copy of the original weights with every adapter merged into its layer."""
    merged = dict(weights)
    for key in adapters:
        if key.endswith(".lora_a"):
            layer = key.removesuffix(".lora_a")
            # mlx-lm names a layer language_model.model.*; the original files call it model.language_model.*
            name = layer.replace("language_model.model.", "model.language_model.", 1)
            merged[f"{name}.weight"] = merged_weight(
                weights[f"{name}.weight"],
                adapters[key],
                adapters[f"{layer}.lora_b"],
                scale,
            )
    return merged
