import json
from datetime import date

import pytest

from ai_workspace.chat import resend

TODAY = date(2026, 11, 19)  # a Thursday


@pytest.mark.parametrize(
    ("question", "wanted"),
    [
        ("can you resend today's news?", True),
        ("send me the digest again", True),
        ("show me today's news", True),
        ("give me today's news please", True),
        ("show me yesterday's news", True),
        ("send Monday's news", True),
        ("give me the news from 18 Nov", True),
        ("what's new in GPT-6.2?", False),
        ("any news about Nvidia?", False),  # a question about a story
        ("any news about Nvidia yesterday?", False),  # no asking verb
    ],
)
def test_a_request_for_the_digest_is_spotted(question, wanted):
    assert resend.wants_digest(question, TODAY) is wanted


@pytest.mark.parametrize(
    ("question", "day"),
    [
        ("resend the news", None),  # no day: the newest digest
        ("resend today's news", TODAY),
        ("resend yesterday's news", date(2026, 11, 18)),
        ("resend Monday's news", date(2026, 11, 16)),
        ("resend thursday's news", TODAY),  # today is a Thursday
        ("resend Friday's news", date(2026, 11, 13)),  # the most recent Friday
        ("resend the news of 18 Nov", date(2026, 11, 18)),
        ("resend the news of Nov 18th", date(2026, 11, 18)),
        ("resend the 3rd November digest", date(2026, 11, 3)),
        ("resend 18/11", date(2026, 11, 18)),
        ("resend 2026-11-17", date(2026, 11, 17)),
        ("resend 25 Dec", date(2025, 12, 25)),  # a date still to come means last year's
        ("resend 31/2", None),  # not a real date
        ("resend 29/2", None),  # 2026 has no 29 Feb
    ],
)
def test_the_day_asked_for_is_understood(question, day):
    assert resend.asked_day(question, TODAY) == day


def test_29_feb_still_to_come_in_a_leap_year_is_no_day():
    # In January 2028, 29 Feb 2028 is still to come, and 2027 has no 29 Feb.
    assert resend.asked_day("resend 29/2", date(2028, 1, 10)) is None


def write_digests(folder, *days):
    folder.mkdir(exist_ok=True)
    for day in days:
        (folder / f"{day}.json").write_text(json.dumps([{"content": day}]))


def test_without_a_day_the_newest_digest_is_loaded(tmp_path):
    write_digests(tmp_path, "2026-11-18", "2026-11-19")
    (tmp_path / "2026-11-20.md").write_text("an old Markdown digest is ignored")

    assert resend.load_digest(tmp_path, None) == [{"content": "2026-11-19"}]


def test_the_digest_of_the_day_asked_for_is_loaded(tmp_path):
    write_digests(tmp_path, "2026-11-18", "2026-11-19")

    assert resend.load_digest(tmp_path, date(2026, 11, 18)) == [
        {"content": "2026-11-18"}
    ]
    assert resend.load_digest(tmp_path, date(2026, 11, 17)) is None


@pytest.mark.parametrize("make_folder", [True, False])
def test_without_any_digest_there_is_nothing_to_resend(tmp_path, make_folder):
    folder = tmp_path / "digests"
    if make_folder:
        folder.mkdir()

    assert resend.load_digest(folder, None) is None
