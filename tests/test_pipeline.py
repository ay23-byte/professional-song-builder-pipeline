import json
import wave

import pytest

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement, write_midi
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


@pytest.mark.parametrize("song_type", ["vocal", "both"])
def test_vocal_build_fails_honestly_until_singing_backend_exists(song_type, tmp_path):
    brief = SongBrief(title="No fake vocals", song_type=song_type, lyrics_mode="generate")
    with pytest.raises(NotImplementedError, match="Vocal synthesis is not available"):
        build_song(brief, tmp_path / "out")
