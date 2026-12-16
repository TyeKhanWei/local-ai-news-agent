from ai_workspace.core import config
from ai_workspace.finetune.training import lora_command


def test_lora_command_trains_the_student_on_the_finetune_folder():
    command = lora_command(10)

    assert command[0] == "mlx_lm.lora"
    assert command[command.index("--model") + 1] == config.STUDENT_WEIGHTS
    assert command[command.index("--data") + 1] == str(config.FINETUNE_DIR)
    assert command[command.index("--iters") + 1] == "10"
    assert command[command.index("--learning-rate") + 1] == str(
        config.LORA_LEARNING_RATE
    )
    assert "--mask-prompt" in command
