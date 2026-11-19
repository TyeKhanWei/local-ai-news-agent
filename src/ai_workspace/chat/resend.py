"""Send a day's digest again when asked: Kopi's first command.

The request is understood by fixed rules, not by the model: the words "resend" or
"digest", or "news" with a verb like "show" and a day. A day can be today,
yesterday, a weekday or a date such as "18 Nov", "Nov 18", "18/11" or "2026-11-18".
"""

import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

# Asking for a day's news with one of these verbs means the whole digest, not one story.
ASKING_VERBS = {"send", "show", "give", "share", "post"}
WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]
MONTHS = {
    name: number
    for number, name in enumerate(
        [
            "jan",
            "feb",
            "mar",
            "apr",
            "may",
            "jun",
            "jul",
            "aug",
            "sep",
            "oct",
            "nov",
            "dec",
        ],
        start=1,
    )
}
ORDINAL = r"(?:st|nd|rd|th)?"


def asked_day(question: str, today: date) -> date | None:
    """Return the day a message asks about, or None if it names no day.

    A weekday means the most recent one, today included. A date without a year that
    is still to come means last year's. A date that does not exist, like 31/2, is no day.
    """
    text = question.lower()
    for found in _dates_in(text, today):
        if found is not None:
            return found
    words = set(re.findall(r"[a-z]+", text))
    if "yesterday" in words:
        return today - timedelta(days=1)
    if "today" in words:
        return today
    for number, name in enumerate(WEEKDAYS):
        if name in words:
            return today - timedelta(days=(today.weekday() - number) % 7)
    return None


def wants_digest(question: str, today: date) -> bool:
    """Say whether a message asks for a digest rather than about one story."""
    words = set(re.findall(r"[a-z]+", question.lower()))
    if "resend" in words or "digest" in words:
        return True
    asks = "news" in words and bool(words & ASKING_VERBS)
    return asks and asked_day(question, today) is not None


def load_digest(folder: Path, day: date | None) -> list[dict[str, Any]] | None:
    """Return the messages of the day's saved digest, or of the newest one when no day is given.

    Returns None when there is no such digest. Files are named by date, so the last
    name in order is the newest.
    """
    if day is not None:
        files = [folder / f"{day.isoformat()}.json"]
    else:
        files = sorted(folder.glob("*.json"))[-1:] if folder.is_dir() else []
    if not files or not files[0].is_file():
        return None
    return json.loads(files[0].read_text(encoding="utf-8"))


def _dates_in(text: str, today: date):
    """Yield each date written in the text: ISO, day/month, "18 Nov" or "Nov 18"."""
    for year, month, day in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text):
        yield _day(int(year), int(month), int(day), today, year_given=True)
    for day, month in re.findall(r"\b(\d{1,2})/(\d{1,2})\b", text):
        yield _day(today.year, int(month), int(day), today, year_given=False)
    for day, name in re.findall(rf"\b(\d{{1,2}}){ORDINAL}\s+([a-z]{{3,}})", text):
        if name[:3] in MONTHS:
            yield _day(today.year, MONTHS[name[:3]], int(day), today, year_given=False)
    for name, day in re.findall(rf"\b([a-z]{{3,}})\s+(\d{{1,2}}){ORDINAL}\b", text):
        if name[:3] in MONTHS:
            yield _day(today.year, MONTHS[name[:3]], int(day), today, year_given=False)


def _day(year: int, month: int, day: int, today: date, year_given: bool) -> date | None:
    try:
        found = date(year, month, day)
    except ValueError:
        return None
    if found > today and not year_given:
        # Last year's date, which may not exist: 29 Feb.
        return _day(year - 1, month, day, today, year_given=True)
    return found
