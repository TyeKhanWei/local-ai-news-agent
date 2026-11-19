import json

import pytest

from ai_workspace.chat import resend


@pytest.mark.parametrize(
    ("question", "wanted"),
    [
        ("can you resend today's news?", True),
        ("send me the digest again", True),
        ("show me today's news", True),
        ("give me today's news please", True),
        ("what's new in GPT-6.2?", False),
        ("any news about Nvidia?", False),  # a question about a story
    ],
)
def test_a_request_for_the_digest_is_spotted(question, wanted):
    assert resend.wants_digest(question) is wanted


def test_the_newest_digest_file_is_loaded(tmp_path):
    for day in ("2026-11-18", "2026-11-19"):
        (tmp_path / f"{day}.json").write_text(json.dumps([{"content": day}]))
    (tmp_path / "2026-11-20.md").write_text("an old Markdown digest is ignored")

    assert resend.latest_digest(tmp_path) == [{"content": "2026-11-19"}]


@pytest.mark.parametrize("make_folder", [True, False])
def test_without_any_digest_there_is_nothing_to_resend(tmp_path, make_folder):
    folder = tmp_path / "digests"
    if make_folder:
        folder.mkdir()

    assert resend.latest_digest(folder) is None
