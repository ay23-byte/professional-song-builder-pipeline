import pytest

from song_builder.brief import SongBrief
from song_builder.openutau import make_ustx_project
from song_builder.vocal_preflight import inspect_vocal_readiness


def test_note_aligned_lyrics_map_entries_to_exact_notes():
    brief = SongBrief(
        title="Explicit alignment", song_type="vocal",
        lyrics="I | want | to | + | sing", lyric_alignment="note",
        duration_seconds=60,
    )
    project = make_ustx_project(brief, "Singer.Test", "English ARPAsing")
    notes = project["voice_parts"][0]["notes"]
    assert [note["lyric"] for note in notes[:5]] == ["I", "want", "to", "+", "sing"]
    assert all(note["lyric"] == "+" for note in notes[5:])


def test_note_aligned_mode_requires_explicit_separators():
    brief = SongBrief(
        title="Missing separators", song_type="vocal",
        lyrics="I want to sing", lyric_alignment="note",
    )
    with pytest.raises(ValueError, match="requires"):
        make_ustx_project(brief, "Singer.Test", "English ARPAsing")


def test_note_aligned_mode_rejects_empty_entries():
    brief = SongBrief(
        title="Empty entry", song_type="vocal",
        lyrics="I || sing", lyric_alignment="note",
    )
    with pytest.raises(ValueError, match="empty entry"):
        make_ustx_project(brief, "Singer.Test", "English ARPAsing")


def test_note_aligned_preflight_reports_manual_syllable_review():
    brief = SongBrief(
        title="Review alignment", song_type="vocal",
        lyrics="[Verse 1]\nI | want | to | + | sing",
        lyric_alignment="note", duration_seconds=60,
    )
    report = inspect_vocal_readiness(brief)
    assert report["score_export_ready"] is True
    assert report["lyric_alignment"] == "note"
    assert any("one-to-one" in warning for warning in report["warnings"])


def test_unknown_lyric_alignment_is_rejected():
    with pytest.raises(ValueError, match="lyric_alignment"):
        SongBrief(title="Bad alignment", lyric_alignment="automatic").validate()
