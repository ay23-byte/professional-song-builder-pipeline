import pathlib
import wave

import numpy as np
import pytest

from song_builder.soundfont_test import run_soundfont_test


def _write_test_wav(path, amplitude=0.2, sample_rate=22050):
    count = sample_rate
    t = np.arange(count) / sample_rate
    mono = (amplitude * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2")
    stereo = np.column_stack([mono, mono])
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(stereo.tobytes())


def test_soundfont_test_generates_midi_and_performs_real_render(monkeypatch, tmp_path):
    from song_builder import audio

    soundfont = tmp_path / "bank.sf2"
    soundfont.write_bytes(b"test bank")
    monkeypatch.setattr(audio.shutil, "which", lambda _name: "/usr/bin/fluidsynth")
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        assert kwargs["timeout"] == 45
        assert kwargs["check"] is True
        generated = tmp_path / "rendered.wav"
        _write_test_wav(generated)
        generated.replace(command[command.index("-F") + 1])
        return type("Result", (), {"stderr": "", "stdout": ""})()

    monkeypatch.setattr(audio.subprocess, "run", fake_run)
    output = tmp_path / "result" / "soundfont-test.wav"
    report = run_soundfont_test(soundfont, output, sample_rate=22050, timeout=45)

    assert len(commands) == 1
    midi_path = pathlib.Path(commands[0][-1])
    assert commands[0][0] == "/usr/bin/fluidsynth"
    assert commands[0][commands[0].index("-r") + 1] == "22050"
    assert report["status"] == "soundfont_render_test_passed"
    assert report["render_test_performed"] is True
    assert report["musical_content_quality_audited"] is False
    assert output.is_file()
    assert not midi_path.exists()  # temporary MIDI is cleaned after the render


def test_soundfont_test_rejects_silent_render_and_removes_output(monkeypatch, tmp_path):
    from song_builder import audio

    soundfont = tmp_path / "bank.sf2"
    soundfont.write_bytes(b"test bank")
    monkeypatch.setattr(audio.shutil, "which", lambda _name: "/usr/bin/fluidsynth")

    def fake_run(command, **_kwargs):
        generated = tmp_path / "silent.wav"
        _write_test_wav(generated, amplitude=0.0)
        generated.replace(command[command.index("-F") + 1])
        return type("Result", (), {"stderr": "", "stdout": ""})()

    monkeypatch.setattr(audio.subprocess, "run", fake_run)
    output = tmp_path / "silent-test.wav"
    with pytest.raises(RuntimeError, match="silent audio"):
        run_soundfont_test(soundfont, output)
    assert not output.exists()


def test_soundfont_test_rejects_invalid_timeout(tmp_path):
    with pytest.raises(ValueError, match="timeout"):
        run_soundfont_test(output=tmp_path / "out.wav", timeout=0)
