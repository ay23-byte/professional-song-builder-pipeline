import pytest

from song_builder.brief import SongBrief
from song_builder.vocal_preflight import inspect_vocal_readiness


def test_vocal_preflight_reports_ready_score_but_not_automatic_render():
    brief = SongBrief(
        title="Test vocal", song_type="vocal", lyrics="Hello world",
        duration_seconds=60,
    )
    report = inspect_vocal_readiness(brief)
    assert report["score_export_ready"] is True
    assert report["lyric_token_count"] == 2
    assert report["melody_note_count"] >= 2
    assert report["singing_wav_synthesis"] == "not_available_automatically"
    assert report["blockers"] == []


def test_vocal_preflight_blocks_missing_lyrics():
    brief = SongBrief(title="Missing lyrics", song_type="both", lyrics="")
    report = inspect_vocal_readiness(brief)
    assert report["score_export_ready"] is False
    assert any("No lyrics" in item for item in report["blockers"])


def test_vocal_preflight_blocks_more_tokens_than_notes(monkeypatch):
    from song_builder import vocal_preflight

    brief = SongBrief(
        title="Crowded lyrics", song_type="vocal",
        lyrics="one two three four five six seven eight nine ten",
        duration_seconds=60,
    )
    monkeypatch.setattr(
        vocal_preflight, "make_arrangement",
        lambda _brief: {"tracks": {"lead": [{"note": 60}, {"note": 62}]},
                        "duration_seconds": 60},
    )
    report = inspect_vocal_readiness(brief)
    assert report["score_export_ready"] is False
    assert "exceed 2 melody notes" in report["blockers"][0]


def test_hindi_hinglish_and_code_switching_raise_review_warnings():
    brief = SongBrief(
        title="Dil Se", song_type="vocal", lyrics="दिल से I will rise",
        languages=("hi", "en", "hi-Latn"), code_switching=True,
    )
    report = inspect_vocal_readiness(brief)
    assert any("Mixed-language" in item for item in report["warnings"])
    assert any("Hindi/Hinglish" in item for item in report["warnings"])


def test_instrumental_brief_rejected_by_vocal_preflight():
    with pytest.raises(ValueError, match="song_type"):
        inspect_vocal_readiness(SongBrief(title="Instrumental"))
