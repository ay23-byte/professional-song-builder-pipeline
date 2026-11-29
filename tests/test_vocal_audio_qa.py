import wave

import numpy as np
import pytest

from song_builder.vocal_audio_qa import inspect_vocal_audio


def write_pcm16(path, samples, sample_rate=44100):
    samples = np.asarray(samples, dtype="<i2")
    channels = 1 if samples.ndim == 1 else samples.shape[1]
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples.tobytes())


def tone(frames=44100, amplitude=6000):
    t = np.arange(frames) / 44100
    return (amplitude * np.sin(2 * np.pi * 220 * t)).astype("<i2")


def test_reports_clean_signal_without_claiming_singing(tmp_path):
    path = tmp_path / "vocal.wav"
    write_pcm16(path, tone())
    report = inspect_vocal_audio(path, expected_duration_seconds=1.0)
    assert report["status"] == "signal_diagnostics_completed"
    assert report["singing_content_verified"] is False
    assert report["warnings"] == []
    assert report["duration_difference_seconds"] == 0.0
    assert report["peak_dbfs"] < 0


def test_flags_clipping_and_dc_offset(tmp_path):
    path = tmp_path / "clipped.wav"
    samples = np.full(44100, 32767, dtype="<i2")
    write_pcm16(path, samples)
    report = inspect_vocal_audio(path)
    assert "possible_digital_clipping" in report["warnings"]
    assert "significant_dc_offset" in report["warnings"]


def test_flags_leading_and_trailing_silence(tmp_path):
    path = tmp_path / "silence.wav"
    samples = np.concatenate([np.zeros(44100 // 2), tone(44100), np.zeros(44100 // 2)])
    write_pcm16(path, samples)
    report = inspect_vocal_audio(path)
    assert "long_leading_silence" in report["warnings"]
    assert "long_trailing_silence" in report["warnings"]


def test_flags_duration_mismatch_and_mostly_silent_audio(tmp_path):
    path = tmp_path / "short.wav"
    samples = np.concatenate([tone(4410), np.zeros(44100 * 2, dtype="<i2")])
    write_pcm16(path, samples)
    report = inspect_vocal_audio(path, expected_duration_seconds=5.0)
    assert "vocal_duration_differs_from_arrangement" in report["warnings"]
    assert "mostly_silent_windows" in report["warnings"]


def test_rejects_non_pcm16_audio(tmp_path):
    path = tmp_path / "wrong.wav"
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(1)
        output.setframerate(44100)
        output.writeframes(bytes(44100))
    with pytest.raises(ValueError, match="16-bit PCM"):
        inspect_vocal_audio(path)
