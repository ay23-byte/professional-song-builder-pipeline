import json

import pytest

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement
from song_builder.lyric_alignment import (
    align_lyrics_to_melody,
    save_lyric_alignment,
    syllabify_word,
)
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


# Automatic syllable-to-melody planning tests

import json

from song_builder.composition import make_arrangement
from song_builder.lyric_alignment import (
    align_lyrics_to_melody,
    save_lyric_alignment,
    syllabify_word,
)


def test_latin_syllabification_preserves_word_and_detects_vowel_groups():
    assert syllabify_word("dil", "hi-Latn") == ["dil"]
    assert syllabify_word("together", "en") == ["to", "get", "her"]


def test_devanagari_syllabification_returns_nonempty_units():
    result = syllabify_word("दिल", "hi")
    assert result
    assert "".join(result) == "दिल"


def test_alignment_maps_hindi_english_hinglish_onto_melody_notes():
    brief = SongBrief(
        title="Code Switch", genre="indian-fusion", mood="hopeful",
        duration_seconds=60, languages=("hi", "en", "hi-Latn"),
        code_switching=True, song_type="vocal", lyrics_mode="provided",
    )
    arrangement = make_arrangement(brief)
    lyrics = (
        "[Verse 1]\n{hi}दिल से नई राह\n"
        "{en}we will rise again\n"
        "{hi-Latn}sapna sach hoga\n"
        "[Chorus]\n{hi}हम साथ चलें"
    )
    report = align_lyrics_to_melody(lyrics, arrangement, brief.effective_languages)
    assert report["summary"]["estimated_syllables"] > 0
    assert report["summary"]["assigned_syllables"] == report["summary"]["estimated_syllables"]
    assert report["summary"]["status"] == "aligned"
    assignments = [item for line in report["lines"] for item in line["assignments"]]
    assert assignments
    assert {item["language"] for item in assignments} == {"hi", "en", "hi-Latn"}
    assert all("midi_note" in item and "beat" in item for item in assignments)
    assert report["limitations"]


def test_alignment_reports_overflow_instead_of_silently_dropping_lyrics():
    arrangement = {
        "tracks": {"lead": [{"beat": 0, "note": 60, "duration_beats": 1, "velocity": 80}]}
    }
    report = align_lyrics_to_melody("[Verse 1]\n{en}one two three", arrangement, ("en",))
    assert report["summary"]["assigned_syllables"] == 1
    assert report["summary"]["unassigned_syllables"] >= 2
    assert report["summary"]["status"] == "insufficient_melody_notes"
    assert report["unassigned"]


def test_alignment_rejects_empty_lyrics_and_missing_melody():
    with pytest.raises(ValueError, match="non-empty"):
        align_lyrics_to_melody("", {"tracks": {"lead": []}})
    with pytest.raises(ValueError, match="lead melody"):
        align_lyrics_to_melody("hello", {"tracks": {"lead": []}})


def test_save_alignment_writes_json_report(tmp_path):
    brief = SongBrief(title="Save", duration_seconds=60)
    arrangement = make_arrangement(brief)
    arrangement_path = tmp_path / "arrangement.json"
    arrangement_path.write_text(json.dumps(arrangement), encoding="utf-8")
    output = tmp_path / "lyric_alignment.json"
    report = save_lyric_alignment(
        "[Verse 1]\nhello there", arrangement_path, output, ("en",)
    )
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["summary"] == report["summary"]
    assert saved["summary"]["coverage"] == 1.0
