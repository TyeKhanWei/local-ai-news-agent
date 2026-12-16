import pytest

from ai_workspace.agent import notes


def test_a_title_becomes_a_safe_file_name_inside_the_folder(tmp_path):
    assert (
        notes.note_path(tmp_path, "Nvidia: week of 14 Dec!")
        == tmp_path.resolve() / "nvidia-week-of-14-dec.md"
    )


@pytest.mark.parametrize("title", ["../../.ssh/id_rsa", "/etc/passwd", "..\\..\\x"])
def test_a_title_cannot_reach_another_folder(tmp_path, title):
    assert notes.note_path(tmp_path, title).parent == tmp_path.resolve()


def test_a_title_without_letters_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(notes.config, "AGENT_NOTES_DIR", tmp_path)

    assert (
        notes.save_note("../..", "text")
        == "Error: a note needs a title with letters or digits."
    )


def test_a_note_is_written_in_the_notes_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(notes.config, "AGENT_NOTES_DIR", tmp_path / "notes")

    assert (
        notes.save_note("Chip news", " Nvidia paused shipments. ")
        == "Saved the note as chip-news.md."
    )
    assert (
        tmp_path / "notes" / "chip-news.md"
    ).read_text() == "Nvidia paused shipments.\n"
