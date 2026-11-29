"""Adapter for user-installed singing renderers.

The adapter never fabricates vocals: it invokes an explicitly configured renderer,
then validates the actual WAV before the production pipeline accepts it.
"""
import json
import math
import shlex
import subprocess
import wave
from dataclasses import asdict
from pathlib import Path\n\nfrom .lyrics import parse_lyric_entries

REQUIRED_PLACEHOLDERS = {"manifest", "output"}


def _inspect_rendered_wav(path, expected_sample_rate=44100):
    target = Path(path)
    if not target.is_file() or target.stat().st_size < 128:
        raise RuntimeError("singing renderer did not create a non-empty WAV file")
    try:
        with wave.open(str(target), "rb") as audio:
            channels = audio.getnchannels()
            sample_width = audio.getsampwidth()
            sample_rate = audio.getframerate()
            frame_count = audio.getnframes()
            compression = audio.getcomptype()
            raw = audio.readframes(frame_count)
    except (wave.Error, EOFError) as error:
        raise RuntimeError(f"singing renderer output is not a readable WAV: {error}") from error
    if compression != "NONE" or sample_width != 2:
        raise RuntimeError("singing renderer must output uncompressed 16-bit PCM WAV")
    if channels not in (1, 2):
        raise RuntimeError("singing renderer WAV must be mono or stereo")
    if sample_rate != expected_sample_rate:
        raise RuntimeError(
            f"singing renderer must output {expected_sample_rate} Hz audio; got {sample_rate} Hz"
        )
    if frame_count < sample_rate // 2:
        raise RuntimeError("singing renderer output is shorter than 0.5 seconds")
    import numpy as np

    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if not samples.size:
        raise RuntimeError("singing renderer output contains no audio samples")
    peak = float(np.max(np.abs(samples)))
    rms = float(np.sqrt(np.mean(np.square(samples))))
    if peak < 0.001 or rms < 0.0005:
        raise RuntimeError(
            "singing renderer output is silent or nearly silent; refusing to package fake vocals"
        )
    if not math.isfinite(peak) or not math.isfinite(rms):
        raise RuntimeError("singing renderer output contains invalid sample values")
    return {
        "status": "wav_format_validated_non_silent",
        "singing_content_verified": False,
        "content_review_note": "Format and signal checks cannot prove that audio is singing; listen to the vocal before release.",
        "sample_rate": sample_rate,
        "channels": channels,
        "bit_depth": 16,
        "duration_seconds": frame_count / sample_rate,
        "peak_dbfs": round(20 * math.log10(max(peak, 1e-12)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-12)), 2),
    }


def render_with_external_backend(command, brief, arrangement_path, midi_path, lyrics_path,
                                 output_path, manifest_path, timeout_seconds=3600):
    """Run a configured renderer using a JSON manifest and validate its real WAV output.

    Command templates must contain {manifest} and {output}. Optional placeholders:
    {midi}, {lyrics}, and {arrangement}. No shell is used.
    """
    if not isinstance(command, str) or not command.strip():
        raise ValueError("singing renderer command must be a non-empty command template")
    try:
        arguments = shlex.split(command, posix=True)
    except ValueError as error:
        raise ValueError(f"invalid singing renderer command: {error}") from error
    if not arguments:
        raise ValueError("singing renderer command is empty")
    placeholders = {
        "manifest": str(Path(manifest_path).resolve()),
        "output": str(Path(output_path).resolve()),
        "midi": str(Path(midi_path).resolve()),
        "lyrics": str(Path(lyrics_path).resolve()),
        "arrangement": str(Path(arrangement_path).resolve()),
    }
    used = set()
    rendered_arguments = []
    for argument in arguments:
        for name, value in placeholders.items():
            marker = "{" + name + "}"
            if marker in argument:
                used.add(name)
                argument = argument.replace(marker, value)
        rendered_arguments.append(argument)
    missing = REQUIRED_PLACEHOLDERS - used
    if missing:
        raise ValueError(
            "singing renderer command must include {manifest} and {output} placeholders"
        )

    manifest = {
        "protocol_version": 1,
        "task": "singing_voice_synthesis",
        "brief": asdict(brief),
        "languages": list(brief.effective_languages),\n        "lyrics_analysis": parse_lyric_entries(\n            brief.lyrics, brief.lyric_alignment, brief.effective_languages\n        ),\n        "language_handling_note": (\n            "Inline {hi}, {en}, and {hi-Latn} markers are parsed into per-entry metadata. "\n            "The renderer must implement the required Hindi/Hinglish phonemization; this adapter does not translate or invent phonemes."\n        ),
        "arrangement_json": placeholders["arrangement"],
        "midi_file": placeholders["midi"],
        "lyrics_file": placeholders["lyrics"],
        "output_wav": placeholders["output"],
        "audio_requirements": {
            "container": "wav",
            "codec": "pcm_s16le",
            "sample_rate_hz": 44100,
            "channels": "mono_or_stereo",
            "must_contain_actual_singing": True,
        },
    }
    manifest_target = Path(manifest_path)
    manifest_target.parent.mkdir(parents=True, exist_ok=True)
    manifest_target.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    Path(output_path).unlink(missing_ok=True)
    try:
        completed = subprocess.run(
            rendered_arguments, check=True, capture_output=True, text=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            f"singing renderer exceeded timeout of {timeout_seconds} seconds"
        ) from error
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or "").strip()[-3000:]
        raise RuntimeError(
            f"singing renderer exited with code {error.returncode}: {detail}"
        ) from error
    report = _inspect_rendered_wav(output_path)
    report.update({
        "backend_command": rendered_arguments[0],
        "stdout_tail": (completed.stdout or "")[-1000:],
        "manifest": str(manifest_target),
    })
    return report
