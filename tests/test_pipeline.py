import json
import wave

import pytest
from ruamel.yaml import YAML

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement, write_midi
from song_builder.openutau import export_ustx, make_ustx_project
from song_builder.pipeline import build_song


def test_invalid_tempo_rejected():
    with pytest.raises(ValueError, match="bpm"):
        SongBrief(title="Test", bpm=20).validate()


def test_midi_header_and_multitrack(tmp_path):
    path = tmp_path / "test.mid"
    write_midi(make_arrangement(SongBrief(title="Test", duration_seconds=60)), path)
    raw = path.read_bytes()
    assert raw.startswith(b"MThd")
    assert int.from_bytes(raw[10:12], "big") >= 4


def test_arrangement_contains_sections_and_parts():
    arrangement = make_arrangement(SongBrief(title="Test", duration_seconds=120))
    assert {section["name"] for section in arrangement["sections"]} >= {"intro", "verse", "chorus"}
    assert {"lead", "bass", "pad", "drums"} == set(arrangement["tracks"])
    assert arrangement["duration_seconds"] >= 120


def test_build_package_renders_stereo_full_length_instrumental(tmp_path):
    output = tmp_path / "out"
    result = build_song(SongBrief(title="Test", duration_seconds=60), output)
    assert "arrangement.mid" in result["files"]
    assert "instrumental.wav" in result["files"]
    with wave.open(str(output / "instrumental.wav"), "rb") as audio:
        assert audio.getnchannels() == 2
        assert audio.getframerate() == 44100
        assert audio.getnframes() > 0
        assert abs(audio.getnframes() / audio.getframerate() - result["duration_seconds"]) < 0.01
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["production_status"] == "synthesized_instrumental_preview"
    assert metadata["audio_render"]["peak_dbfs"] <= -0.9
    assert metadata["audio_render"]["renderer"] in {"cpu_synth", "fluidsynth_soundfont"}


@pytest.mark.parametrize("song_type", ["vocal", "instrumental", "both"])
def test_song_type_contract(song_type):
    brief = SongBrief(title="Contract test", song_type=song_type)
    brief.validate()
    assert brief.song_type == song_type


def test_multilingual_code_switching_contract():
    brief = SongBrief(
        title="Dil Se", song_type="vocal", language="multilingual",
        languages=("hi", "en", "hi-Latn"), code_switching=True, lyrics_mode="generate",
    )
    brief.validate()
    assert brief.effective_languages == ("hi", "en", "hi-Latn")


def test_legacy_language_brief_is_normalized():
    brief = SongBrief(title="Legacy", language="Hinglish")
    assert brief.effective_languages == ("hi-Latn",)


def test_invalid_language_tag_rejected():
    with pytest.raises(ValueError, match="BCP-47"):
        SongBrief(title="Bad language", languages=("not a language",)).validate()


def test_full_song_duration_range():
    SongBrief(title="Full song", duration_seconds=360).validate()
    with pytest.raises(ValueError, match="60..600"):
        SongBrief(title="Too short", duration_seconds=30).validate()


def test_vocal_job_cannot_claim_instrumental_lyrics_mode():
    with pytest.raises(ValueError, match="lyrics_mode"):
        SongBrief(title="Bad mode", song_type="both", lyrics_mode="instrumental").validate()


@pytest.mark.parametrize("song_type", ["vocal", "both"])
def test_vocal_build_fails_honestly_until_singing_backend_exists(song_type, tmp_path):
    brief = SongBrief(title="No fake vocals", song_type=song_type, lyrics_mode="generate")
    with pytest.raises(NotImplementedError, match="Vocal synthesis is not available"):
        build_song(brief, tmp_path / "out")


def test_openutau_export_contains_score_and_real_lyrics(tmp_path):
    brief = SongBrief(
        title="Rise Again", song_type="vocal", lyrics_mode="provided",
        lyrics="[Verse 1]\nThe night is long but lights remain\n[Chorus]\nI rise again",
        duration_seconds=60,
    )
    result = export_ustx(brief, tmp_path / "rise.ustx", "Singer.Test", "English ARPAsing")
    assert result["production_status"] == "openutau_project_exported_not_rendered"
    project = YAML(typ="safe").load((tmp_path / "rise.ustx").read_text(encoding="utf-8"))
    assert project["ustx_version"] == "0.9"
    assert project["tracks"][0]["singer"] == "Singer.Test"
    notes = project["voice_parts"][0]["notes"]
    assert notes[0]["lyric"] == "The"
    assert notes[1]["lyric"] == "night"
    assert all(note["tone"] >= 0 for note in notes)


def test_openutau_requires_singer_phonemizer_and_lyrics():
    brief = SongBrief(title="No lyrics", song_type="vocal")
    with pytest.raises(ValueError, match="supplied lyrics"):
        make_ustx_project(brief, "Singer.Test", "English ARPAsing")
    brief = SongBrief(title="Has lyrics", song_type="vocal", lyrics="hello world")
    with pytest.raises(ValueError, match="singer_id"):
        make_ustx_project(brief, " ", "English ARPAsing")
    with pytest.raises(ValueError, match="phonemizer"):
        make_ustx_project(brief, "Singer.Test", " ")


def test_openutau_rejects_instrumental_brief():
    with pytest.raises(ValueError, match="song_type"):
        make_ustx_project(SongBrief(title="Instrumental"), "Singer.Test", "English ARPAsing")
