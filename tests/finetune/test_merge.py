import mlx.core as mx

from ai_workspace.finetune.merge import load_weights, merge_adapters, merged_weight

WEIGHT = mx.array([[1.0, 0.0, 2.0], [0.0, 1.0, -1.0]])  # 3 inputs, 2 outputs
LORA_A = mx.array([[1.0], [2.0], [0.0]])  # 3 inputs to rank 1
LORA_B = mx.array([[0.5, -1.0]])  # rank 1 to 2 outputs


def test_the_merged_weight_gives_the_same_output_as_the_weight_plus_its_adapter():
    x = mx.array([[1.0, 2.0, 3.0]])

    with_adapter = x @ WEIGHT.T + 20 * (x @ LORA_A) @ LORA_B
    merged = x @ merged_weight(WEIGHT, LORA_A, LORA_B, 20).T

    assert mx.allclose(merged, with_adapter)


def test_adapters_are_merged_into_the_layer_of_the_same_name_and_the_rest_stays():
    weights = {
        "model.language_model.layers.0.mlp.up_proj.weight": WEIGHT,
        "model.visual.merger.weight": WEIGHT,
    }
    adapters = {
        "language_model.model.layers.0.mlp.up_proj.lora_a": LORA_A,
        "language_model.model.layers.0.mlp.up_proj.lora_b": LORA_B,
    }

    merged = merge_adapters(weights, adapters, 20)

    assert mx.array_equal(
        merged["model.language_model.layers.0.mlp.up_proj.weight"],
        merged_weight(WEIGHT, LORA_A, LORA_B, 20),
    )
    assert merged["model.visual.merger.weight"] is WEIGHT


def test_weights_are_loaded_by_name(tmp_path):
    mx.save_safetensors(str(tmp_path / "w.safetensors"), {"layer.weight": WEIGHT})

    assert mx.array_equal(
        load_weights(tmp_path / "w.safetensors")["layer.weight"], WEIGHT
    )
