import wave

import pytest

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement, write_midi
from song_builder.pipeline import build_song


def test_invalid_tempo_rejected():
    with pytest.raises(ValueError, match="bpm"):
        SongBrief(title="Test", bpm=20).validate()

def test_midi_header(tmp_path):
    path = tmp_path / "test.mid"
    write_midi(make_arrangement(SongBrief(title="Test")), path)
    assert path.read_bytes().startswith(b"MThd")

def test_build_package(tmp_path):
    result = build_song(SongBrief(title="Test", duration_seconds=60), tmp_path / "out")
    assert "arrangement.mid" in result["files"]
    assert "instrumental-demo.wav" in result["files"]
    with wave.open(str(tmp_path / "out" / "instrumental-demo.wav")) as audio:
        assert audio.getnframes() > 0

@pytest.mark.parametrize("song_type", ["vocal", "instrumental", "both"])
def test_song_type_contract(song_type):
    brief = SongBrief(title="Contract test", song_type=song_type)
    brief.validate()
    assert brief.song_type == song_type


def test_multilingual_code_switching_contract():
    brief = SongBrief(title="Dil Se", song_type="vocal", language="multilingual", languages=("hi", "en", "hi-Latn"), code_switching=True, lyrics_mode="generate")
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
