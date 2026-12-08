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


@pytest.mark.parametrize(
    ("content", "question"),
    [
        ("<@99> give me the details", "give me the details"),
        ("tell me more <@!99>  please", "tell me more please"),
        ("<@99>", ""),
    ],
)
def test_the_mention_is_taken_out_of_the_question(content, question):
    assert bot.question_from(content, BOT) == question


def test_a_bare_mention_gets_a_greeting_without_the_model():
    def model_must_not_be_asked(question, database, now):
        pytest.fail(f"asked {question!r} at {now} with {database}")

    assert bot.reply_to("", model_must_not_be_asked) == bot.GREETING


def test_when_the_model_is_down_the_bot_says_so(monkeypatch, tmp_path):
    def model_down(question, database, now):
        database.execute("SELECT 1")  # it gets an open database
        raise ConnectionRefusedError(f"{question} at {now}")

    monkeypatch.setattr(bot.config, "DATABASE_PATH", tmp_path / "news.db")
    assert bot.reply_to("what is new?", model_down) == bot.MODEL_DOWN


def test_a_question_goes_to_the_answer_it_is_given_with_the_time_now(
    monkeypatch, tmp_path
):
    asked = []

    def given_answer(question, database, now):
        database.execute("SELECT 1")  # it gets an open database
        asked.append((question, now.tzinfo))
        return "Colette Kress leads Nvidia [1]."

    monkeypatch.setattr(bot.config, "DATABASE_PATH", tmp_path / "news.db")

    reply = bot.reply_to("who leads Nvidia?", given_answer)

    assert reply == "Colette Kress leads Nvidia [1]."
    assert asked == [("who leads Nvidia?", bot.UTC)]
