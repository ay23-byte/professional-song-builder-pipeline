import wave

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement, write_midi
from song_builder.pipeline import build_song


def test_invalid_tempo_rejected():
    try:
        SongBrief(title="Test", bpm=20).validate()
    except ValueError as exc:
        assert "bpm" in str(exc)
    else:
        raise AssertionError("expected validation error")


def test_midi_header(tmp_path):
    path = tmp_path / "test.mid"
    write_midi(make_arrangement(SongBrief(title="Test")), path)
    assert path.read_bytes().startswith(b"MThd")


def test_build_package(tmp_path):
    result = build_song(SongBrief(title="Test", duration_seconds=15), tmp_path / "out")
    assert "arrangement.mid" in result["files"]
    assert "instrumental-demo.wav" in result["files"]
    with wave.open(str(tmp_path / "out" / "instrumental-demo.wav")) as audio:
        assert audio.getnframes() > 0
