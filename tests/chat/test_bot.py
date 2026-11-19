import pytest

from ai_workspace.chat import bot

OWNER, STRANGER, BOT = 1, 2, 99


@pytest.mark.parametrize(
    ("author", "mentioned", "answer"),
    [
        (OWNER, True, True),
        (OWNER, False, False),  # an ordinary message in the channel
        (STRANGER, True, False),  # only the owner may use the local model
        (BOT, True, False),  # never answer itself
    ],
)
def test_only_a_mention_from_the_owner_is_answered(author, mentioned, answer):
    assert bot.should_answer(author, OWNER, mentioned) is answer
