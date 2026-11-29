import json
import math
import shlex
import struct
import sys
import wave

import pytest

from song_builder.brief import SongBrief
from song_builder.pipeline import build_song
from song_builder.singing_backend import render_with_external_backend


def _make_renderer_script(path, silent=False):
    signal = "0" if silent else "int(5000 * math.sin(2 * math.pi * 220 * index / 44100))"
    path.write_text(
        "import json, math, struct, sys, wave\n"
        "manifest = json.load(open(sys.argv[sys.argv.index('--manifest') + 1], encoding='utf-8'))\n"
        "target = sys.argv[sys.argv.index('--output') + 1]\n"
        "with wave.open(target, 'wb') as output:\n"
        "    output.setnchannels(1)\n"
        "    output.setsampwidth(2)\n"
        "    output.setframerate(44100)\n"
        f"    output.writeframes(b''.join(struct.pack('<h', {signal}) for index in range(44100)))\n",
        encoding="utf-8",
    )


def _command(script):
    return (
        f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} "
        "--manifest {manifest} --output {output}"
    )


def test_external_renderer_receives_manifest_and_produces_validated_wav(tmp_path):
    script = tmp_path / "renderer.py"
    _make_renderer_script(script)
    brief = SongBrief(title="Renderer protocol", song_type="vocal", lyrics="Sing this")
    arrangement = tmp_path / "arrangement.json"
    arrangement.write_text("{}", encoding="utf-8")
    midi = tmp_path / "song.mid"
    midi.write_bytes(b"MThd")
    lyrics = tmp_path / "lyrics.txt"
    lyrics.write_text("Sing this", encoding="utf-8")
    report = render_with_external_backend(
        _command(script), brief, arrangement, midi, lyrics,
        tmp_path / "vocal.wav", tmp_path / "manifest.json",
    )
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert report["status"] == "rendered_and_audio_validated"
    assert report["sample_rate"] == 44100
    assert manifest["task"] == "singing_voice_synthesis"
    assert manifest["brief"]["title"] == "Renderer protocol"
    assert manifest["audio_requirements"]["must_contain_actual_singing"] is True


def test_external_renderer_rejects_silent_output(tmp_path):
    script = tmp_path / "silent_renderer.py"
    _make_renderer_script(script, silent=True)
    brief = SongBrief(title="Silent renderer", song_type="vocal", lyrics="Hello")
    paths = [tmp_path / name for name in ("arrangement.json", "song.mid", "lyrics.txt")]
    paths[0].write_text("{}", encoding="utf-8")
    paths[1].write_bytes(b"MThd")
    paths[2].write_text("Hello", encoding="utf-8")
    with pytest.raises(RuntimeError, match="silent or nearly silent"):
        render_with_external_backend(
            _command(script), brief, *paths, tmp_path / "vocal.wav",
            tmp_path / "manifest.json",
        )


def test_external_renderer_requires_manifest_and_output_placeholders(tmp_path):
    brief = SongBrief(title="Missing placeholders", song_type="vocal", lyrics="Hello")
    with pytest.raises(ValueError, match="must include"):
        render_with_external_backend(
            "python renderer.py", brief, tmp_path / "arrangement.json",
            tmp_path / "song.mid", tmp_path / "lyrics.txt",
            tmp_path / "vocal.wav", tmp_path / "manifest.json",
        )


def test_build_song_runs_renderer_then_mixes_actual_vocal(tmp_path):
    script = tmp_path / "renderer.py"
    _make_renderer_script(script)
    brief = SongBrief(
        title="Integrated renderer", song_type="both", lyrics="A real sung line",
        duration_seconds=60,
    )
    output = tmp_path / "song"
    result = build_song(brief, output, singing_renderer=_command(script))
    assert result["production_status"] == "assembled_with_external_singing_renderer"
    assert (output / "vocal.wav").is_file()
    assert (output / "master.wav").is_file()
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["singing_render"]["status"] == "rendered_and_audio_validated"
    assert metadata["production_status"] == "assembled_with_external_singing_renderer"


def test_build_rejects_both_renderer_and_manual_vocal(tmp_path):
    with pytest.raises(ValueError, match="either"):
        build_song(
            SongBrief(title="Ambiguous", song_type="vocal", lyrics="Hello"),
            tmp_path / "song", vocal_wav="vocal.wav", singing_renderer="renderer {manifest} {output}",
        )
