import asyncio
from types import SimpleNamespace
from typing import cast

import pytest
from discord import RawReactionActionEvent

from ai_workspace.chat import bot
from ai_workspace.core import config
from ai_workspace.core.storage.articles import Article, save_new_articles
from ai_workspace.core.storage.digests import save_digest_message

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


@pytest.mark.parametrize(
    ("emoji", "user", "rating"),
    [
        ("👍", OWNER, True),
        ("👎", OWNER, False),
        ("👍🏽", OWNER, True),  # the same emoji with a skin tone
        ("❤️", OWNER, None),  # any other emoji is not a rating
        ("👍", STRANGER, None),  # only the owner rates
        ("👍", BOT, None),
    ],
)
def test_only_the_owners_thumbs_are_ratings(emoji, user, rating):
    assert bot.rating_from_reaction(emoji, user, OWNER) is rating


def test_a_thumb_under_a_saved_card_rates_its_article_and_other_reactions_do_not(
    monkeypatch, database, tmp_path
):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "data" / "news.db")
    save_new_articles(database, [Article("Example", "https://e.com/a", "A", None, "x")])
    save_digest_message(database, 7, "https://e.com/a")
    kopi = bot.NewsBot(answer=lambda *_: "")
    kopi.owner_id = OWNER

    def react(emoji, user, message_id):
        # Only the three fields Kopi reads; a real event needs a live gateway message.
        payload = SimpleNamespace(emoji=emoji, user_id=user, message_id=message_id)
        asyncio.run(kopi.on_raw_reaction_add(cast(RawReactionActionEvent, payload)))

    react("❤️", OWNER, 7)  # not a thumb
    react("👍", STRANGER, 7)  # not the owner
    react("👍", OWNER, 8)  # not a saved card
    assert database.execute("SELECT COUNT(*) FROM ratings").fetchone() == (0,)

    react("👍", OWNER, 7)
    react("👎", OWNER, 7)  # the latest reaction wins
    assert database.execute("SELECT url, useful FROM ratings").fetchall() == [
        ("https://e.com/a", 0)
    ]
