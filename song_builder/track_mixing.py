"""Mix separately rendered language vocal tracks into one aligned PCM16 vocal stem."""
from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np


def _read_track(path):
    with wave.open(str(path), "rb") as source:
        if source.getcomptype() != "NONE" or source.getsampwidth() != 2:
            raise ValueError(f"{path}: expected uncompressed 16-bit PCM WAV")
        channels = source.getnchannels()
        rate = source.getframerate()
        frames = source.getnframes()
        if channels not in (1, 2):
            raise ValueError(f"{path}: expected mono or stereo WAV")
        samples = np.frombuffer(source.readframes(frames), dtype="<i2")
    return samples.reshape(-1, channels).astype(np.float32) / 32768.0, rate


def mix_openutau_language_tracks(manifest_path, track_paths, output_path, ceiling_dbfs=-1.0):
    """Align language tracks at time zero, sum them, and apply peak-only safety gain.

    The manifest is used to require exactly one rendered WAV for each language track.
    Inputs must share a sample rate. Short tracks are zero-padded to the longest track.
    """
    manifest_file = Path(manifest_path)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    expected = [item["language"] for item in manifest.get("tracks", [])]
    if not expected:
        raise ValueError("render manifest contains no language tracks")
    if len(expected) != len(set(expected)):
        raise ValueError("render manifest contains duplicate language tracks")
    supplied = dict(track_paths)
    if len(supplied) != len(track_paths):
        raise ValueError("duplicate --track-wav language entries are not allowed")
    missing = sorted(set(expected) - set(supplied))
    unexpected = sorted(set(supplied) - set(expected))
    if missing or unexpected:
        raise ValueError(
            f"track mapping must match manifest languages; missing={missing}, unexpected={unexpected}"
        )
    if not -12.0 <= ceiling_dbfs <= 0.0:
        raise ValueError("--ceiling-dbfs must be between -12 and 0 dBFS")

    loaded = []
    sample_rate = None
    max_frames = 0
    for language in expected:
        path = Path(supplied[language])
        if not path.is_file():
            raise FileNotFoundError(f"rendered track for {language} not found: {path}")
        samples, rate = _read_track(path)
        if sample_rate is None:
            sample_rate = rate
        elif rate != sample_rate:
            raise ValueError(f"sample-rate mismatch for {language}: {rate} != {sample_rate}")
        if samples.shape[1] == 1:
            samples = np.repeat(samples, 2, axis=1)
        loaded.append((language, samples))
        max_frames = max(max_frames, len(samples))

    mix = np.zeros((max_frames, 2), dtype=np.float32)
    for _, samples in loaded:
        mix[:len(samples)] += samples
    raw_peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    ceiling = 10 ** (ceiling_dbfs / 20.0)
    safety_gain = min(1.0, ceiling / raw_peak) if raw_peak else 1.0
    mix *= safety_gain
    pcm = np.round(np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(pcm.tobytes())

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    rms = float(np.sqrt(np.mean(np.square(mix)))) if mix.size else 0.0
    return {
        "output": str(target),
        "languages": expected,
        "track_count": len(loaded),
        "sample_rate": sample_rate,
        "channels": 2,
        "duration_seconds": max_frames / sample_rate,
        "peak_safety_gain_db": round(20 * math.log10(max(safety_gain, 1e-12)), 2),
        "peak_dbfs": round(20 * math.log10(max(peak, 1e-12)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-12)), 2),
        "alignment": "all tracks start at time zero; shorter tracks zero-padded",
        "processing": "linear sum with peak-only safety gain; no EQ, compression, timing correction, or mastering",
        "singing_content_verified": False,
    }
