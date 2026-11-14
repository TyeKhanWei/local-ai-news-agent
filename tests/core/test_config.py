from ai_workspace.core import config


def test_env_file_lines_become_settings(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# a comment\n\nDISCORD_WEBHOOK_URL = https://example.com/hook\nOTHER=two=parts\n",
        encoding="utf-8",
    )

    assert config.read_env_file(env_file) == {
        "DISCORD_WEBHOOK_URL": "https://example.com/hook",
        "OTHER": "two=parts",
    }


def test_a_missing_env_file_gives_no_settings(tmp_path):
    assert config.read_env_file(tmp_path / ".env") == {}
