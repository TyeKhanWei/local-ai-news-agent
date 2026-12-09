import runpy
import subprocess
import sys
from pathlib import Path

SCRIPT = str(Path(__file__).parents[2] / "scripts" / "train_student.py")


def test_the_steps_argument_reaches_the_training_command(monkeypatch):
    commands = []
    monkeypatch.setattr(
        subprocess, "run", lambda command, **_options: commands.append(command)
    )
    monkeypatch.setattr(sys, "argv", ["train_student.py", "10"])

    runpy.run_path(SCRIPT, run_name="__main__")

    [command] = commands
    assert command[command.index("--iters") + 1] == "10"
