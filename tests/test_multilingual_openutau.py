import pytest

from song_builder.brief import SongBrief
from song_builder.openutau import make_ustx_project


def _brief():
    return SongBrief(
        title="Dil Se Rise",
        song_type="vocal",
        languages=("hi", "en", "hi-Latn"),
        code_switching=True,
        lyric_alignment="note",
        lyrics="{hi}दिल | {hi}से | {en}my | {en}heart | {hi-Latn}dhadke | {hi-Latn}aaj",
        duration_seconds=60,
    )


def _renderers():
    return (
        {"hi": "HindiSinger", "en": "EnglishSinger", "hi-Latn": "HinglishSinger"},
        {"hi": "Hindi phonemizer", "en": "English ARPAsing", "hi-Latn": "Hinglish phonemizer"},
    )


def test_code_switched_lyrics_export_to_separate_language_tracks():
    singers, phonemizers = _renderers()
    project = make_ustx_project(
        _brief(), language_singers=singers, language_phonemizers=phonemizers
    )
    assert [track["track_name"] for track in project["tracks"]] == [
        "Lead Vocal (hi)", "Lead Vocal (en)", "Lead Vocal (hi-Latn)"
    ]
    assert [track["singer"] for track in project["tracks"]] == [
        "HindiSinger", "EnglishSinger", "HinglishSinger"
    ]
    assert [track["phonemizer"] for track in project["tracks"]] == [
        "Hindi phonemizer", "English ARPAsing", "Hinglish phonemizer"
    ]
    assert [note["lyric"] for note in project["voice_parts"][0]["notes"][:2]] == ["दिल", "से"]
    assert [note["lyric"] for note in project["voice_parts"][1]["notes"][:2]] == ["my", "heart"]
    assert [note["lyric"] for note in project["voice_parts"][2]["notes"][:2]] == ["dhadke", "aaj"]
    assert [part["track_no"] for part in project["voice_parts"]] == [0, 1, 2]


def test_mixed_language_export_requires_a_singer_and_phonemizer_per_language():
    with pytest.raises(ValueError, match="explicit singer IDs"):
        make_ustx_project(_brief(), "OneSinger", "English ARPAsing")


def test_single_language_export_keeps_legacy_arguments():
    brief = SongBrief(
        title="English song", song_type="vocal", lyrics="hello | world",
        lyric_alignment="note", duration_seconds=60,
    )
    project = make_ustx_project(brief, "Singer.English", "English ARPAsing")
    assert len(project["tracks"]) == 1
    assert project["tracks"][0]["singer"] == "Singer.English"
    assert project["tracks"][0]["phonemizer"] == "English ARPAsing"
