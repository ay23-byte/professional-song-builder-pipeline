import json
import wave

import numpy as np
import pytest

from song_builder.track_mixing import mix_openutau_language_tracks


def _write_wav(path, samples, rate=44100, channels=1):
    values = np.asarray(samples, dtype=np.float32).reshape(-1, channels)
    pcm = np.round(np.clip(values, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(pcm.tobytes())


def _manifest(path, languages=("hi", "en", "hi-Latn")):
    path.write_text(json.dumps({"tracks": [{"language": item} for item in languages]}))


def test_mixes_all_language_tracks_and_pads_shorter_track(tmp_path):
    manifest = tmp_path / "render-manifest.json"
    _manifest(manifest, ("hi", "en"))
    hindi = tmp_path / "hi.wav"
    english = tmp_path / "en.wav"
    _write_wav(hindi, [0.2] * 100)
    _write_wav(english, [0.1] * 60)
    output = tmp_path / "vocals.wav"

    report = mix_openutau_language_tracks(
        manifest, [("en", english), ("hi", hindi)], output
    )

    assert report["languages"] == ["hi", "en"]
    assert report["track_count"] == 2
    assert report["duration_seconds"] == pytest.approx(100 / 44100)
    assert report["singing_content_verified"] is False
    with wave.open(str(output), "rb") as result:
        assert result.getnchannels() == 2
        assert result.getsampwidth() == 2
        assert result.getnframes() == 100
        rendered = np.frombuffer(result.readframes(100), dtype="<i2")
    assert np.max(np.abs(rendered)) > 0


def test_requires_exact_manifest_language_mapping(tmp_path):
    manifest = tmp_path / "manifest.json"
    _manifest(manifest, ("hi", "en"))
    hindi = tmp_path / "hi.wav"
    _write_wav(hindi, [0.1] * 10)
    with pytest.raises(ValueError, match="missing"):
        mix_openutau_language_tracks(manifest, [("hi", hindi)], tmp_path / "out.wav")


def test_rejects_sample_rate_mismatch(tmp_path):
    manifest = tmp_path / "manifest.json"
    _manifest(manifest, ("hi", "en"))
    hindi = tmp_path / "hi.wav"
    english = tmp_path / "en.wav"
    _write_wav(hindi, [0.1] * 10, rate=44100)
    _write_wav(english, [0.1] * 10, rate=48000)
    with pytest.raises(ValueError, match="sample-rate mismatch"):
        mix_openutau_language_tracks(
            manifest, [("hi", hindi), ("en", english)], tmp_path / "out.wav"
        )


def test_applies_peak_safety_to_sum(tmp_path):
    manifest = tmp_path / "manifest.json"
    _manifest(manifest, ("hi", "en"))
    hindi = tmp_path / "hi.wav"
    english = tmp_path / "en.wav"
    _write_wav(hindi, [0.8] * 20)
    _write_wav(english, [0.8] * 20)
    report = mix_openutau_language_tracks(
        manifest, [("hi", hindi), ("en", english)], tmp_path / "out.wav"
    )
    assert report["peak_dbfs"] <= -1.0
    assert report["peak_safety_gain_db"] < 0
