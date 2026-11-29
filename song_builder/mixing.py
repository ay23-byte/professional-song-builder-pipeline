"""Deterministic assembly of a user-rendered vocal WAV with the instrumental stem.

This module does not synthesize singing. It validates and mixes real PCM16 vocal audio.
"""
import math
import shutil
import wave
from pathlib import Path

import numpy as np


def _read_pcm16(path):
    with wave.open(str(path), "rb") as source:
        if source.getcomptype() != "NONE" or source.getsampwidth() != 2:
            raise ValueError("vocal WAV must be uncompressed 16-bit PCM")
        channels = source.getnchannels()
        rate = source.getframerate()
        frames = source.getnframes()
        if channels not in (1, 2):
            raise ValueError("vocal WAV must be mono or stereo")
        raw = source.readframes(frames)
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    return samples.reshape(-1, channels), rate


def _write_stereo_pcm16(path, samples, sample_rate):
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(pcm.tobytes())


def assemble_vocal_mix(instrumental_path, vocal_path, output_path,
                       vocal_gain_db=0.0, instrumental_gain_db=-5.0,
                       ceiling_dbfs=-1.0):
    """Mix real PCM16 vocals with the instrumental, preserving stems separately.

    The vocal is centered when mono. Shorter sources are zero-padded; longer vocals
    are trimmed to the arrangement duration. A transparent peak safety gain is
    applied to the complete mix; this is not LUFS mastering or a loudness target.
    """
    instrumental, instrumental_rate = _read_pcm16(instrumental_path)
    vocal, vocal_rate = _read_pcm16(vocal_path)
    if instrumental_rate != vocal_rate:
        raise ValueError(
            f"sample-rate mismatch: instrumental={instrumental_rate}, vocal={vocal_rate}; "
            "resample the vocal to the instrumental sample rate first"
        )
    if instrumental.shape[1] == 1:
        instrumental = np.repeat(instrumental, 2, axis=1)
    if vocal.shape[1] == 1:
        vocal = np.repeat(vocal, 2, axis=1)
    target_frames = len(instrumental)
    if len(vocal) < target_frames:
        vocal = np.pad(vocal, ((0, target_frames - len(vocal)), (0, 0)))
    else:
        vocal = vocal[:target_frames]

    instrumental_gain = 10 ** (instrumental_gain_db / 20.0)
    vocal_gain = 10 ** (vocal_gain_db / 20.0)
    mix = instrumental * instrumental_gain + vocal * vocal_gain
    raw_peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    ceiling = 10 ** (ceiling_dbfs / 20.0)
    safety_gain = min(1.0, ceiling / raw_peak) if raw_peak else 1.0
    mix *= safety_gain
    _write_stereo_pcm16(output_path, mix, instrumental_rate)

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    rms = float(np.sqrt(np.mean(np.square(mix)))) if mix.size else 0.0
    return {
        "renderer": "external_vocal_wav_mix",
        "sample_rate": instrumental_rate,
        "channels": 2,
        "bit_depth": 16,
        "duration_seconds": target_frames / instrumental_rate,
        "vocal_gain_db": vocal_gain_db,
        "instrumental_gain_db": instrumental_gain_db,
        "peak_safety_gain_db": round(20 * math.log10(max(safety_gain, 1e-12)), 2),
        "peak_dbfs": round(20 * math.log10(max(peak, 1e-12)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-12)), 2),
        "mastering_note": (
            "Peak-safe stem mix only; no LUFS/true-peak certified mastering, EQ, "
            "de-essing, compression, or vocal alignment is claimed."
        ),
    }


def preserve_vocal_stem(source, destination):
    """Copy the original rendered vocal unchanged into the production package."""
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return str(target)
