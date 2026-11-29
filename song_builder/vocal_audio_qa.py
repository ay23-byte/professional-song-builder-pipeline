"""Signal-level quality diagnostics for rendered vocal WAVs.

These measurements can identify common technical defects, but cannot prove that a
recording contains singing or judge its musical/performance quality.
"""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np


def inspect_vocal_audio(path, expected_duration_seconds=None, silence_threshold_dbfs=-60.0):
    """Return transparent signal diagnostics and warnings for a PCM16 vocal WAV."""
    target = Path(path)
    if not target.is_file() or target.stat().st_size < 128:
        raise ValueError("vocal WAV is missing or too small to inspect")
    try:
        with wave.open(str(target), "rb") as audio:
            channels = audio.getnchannels()
            sample_width = audio.getsampwidth()
            sample_rate = audio.getframerate()
            frame_count = audio.getnframes()
            compression = audio.getcomptype()
            raw = audio.readframes(frame_count)
    except (wave.Error, EOFError) as error:
        raise ValueError(f"vocal audio is not a readable WAV: {error}") from error

    if compression != "NONE" or sample_width != 2:
        raise ValueError("vocal WAV must be uncompressed 16-bit PCM")
    if channels not in (1, 2):
        raise ValueError("vocal WAV must be mono or stereo")
    if sample_rate <= 0 or frame_count <= 0:
        raise ValueError("vocal WAV must contain frames at a valid sample rate")

    pcm = np.frombuffer(raw, dtype="<i2")
    if pcm.size != frame_count * channels:
        raise ValueError("vocal WAV frame data is truncated")
    samples = pcm.reshape(-1, channels).astype(np.float64) / 32768.0
    if not np.isfinite(samples).all():
        raise ValueError("vocal WAV contains invalid sample values")

    peak = float(np.max(np.abs(samples)))
    rms = float(np.sqrt(np.mean(np.square(samples))))
    channel_dc = np.mean(samples, axis=0)
    clipping_count = int(np.count_nonzero(np.abs(pcm.astype(np.int32)) >= 32760))
    clipping_ratio = clipping_count / int(pcm.size)
    duration = frame_count / sample_rate

    threshold = 10 ** (silence_threshold_dbfs / 20.0)
    window_frames = max(1, int(sample_rate * 0.02))
    mono_for_windows = np.mean(samples, axis=1)
    window_rms = []
    for start in range(0, frame_count, window_frames):
        window = mono_for_windows[start:start + window_frames]
        window_rms.append(float(np.sqrt(np.mean(np.square(window)))))
    audible_windows = [value >= threshold for value in window_rms]
    first_audible = next((index for index, audible in enumerate(audible_windows) if audible), None)
    last_audible = next((index for index in range(len(audible_windows) - 1, -1, -1)
                         if audible_windows[index]), None)
    leading_silence = duration if first_audible is None else min(
        duration, first_audible * window_frames / sample_rate
    )
    trailing_silence = duration if last_audible is None else min(
        duration, (frame_count - last_audible * window_frames) / sample_rate
    )
    silent_window_ratio = (
        sum(not audible for audible in audible_windows) / len(audible_windows)
        if audible_windows else 1.0
    )
    dc_max = float(np.max(np.abs(channel_dc)))
    warnings = []
    if peak < 0.001 or rms < 0.0005:
        warnings.append("audio_is_silent_or_nearly_silent")
    if clipping_ratio > 0.001:
        warnings.append("possible_digital_clipping")
    if dc_max > 0.02:
        warnings.append("significant_dc_offset")
    if leading_silence >= 0.5:
        warnings.append("long_leading_silence")
    if trailing_silence >= 0.5:
        warnings.append("long_trailing_silence")
    if silent_window_ratio > 0.8:
        warnings.append("mostly_silent_windows")
    duration_difference = None
    if expected_duration_seconds is not None:
        duration_difference = duration - float(expected_duration_seconds)
        if abs(duration_difference) > 1.0:
            warnings.append("vocal_duration_differs_from_arrangement")

    return {
        "status": "signal_diagnostics_completed",
        "singing_content_verified": False,
        "sample_rate": sample_rate,
        "channels": channels,
        "bit_depth": 16,
        "duration_seconds": round(duration, 4),
        "peak_dbfs": round(20 * math.log10(max(peak, 1e-12)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-12)), 2),
        "clipped_sample_ratio": round(clipping_ratio, 8),
        "dc_offset_per_channel": [round(float(value), 6) for value in channel_dc],
        "leading_silence_seconds": round(leading_silence, 4),
        "trailing_silence_seconds": round(trailing_silence, 4),
        "silent_20ms_window_ratio": round(silent_window_ratio, 4),
        "expected_duration_seconds": expected_duration_seconds,
        "duration_difference_seconds": (
            round(duration_difference, 4) if duration_difference is not None else None
        ),
        "warnings": warnings,
        "review_note": (
            "Signal diagnostics cannot verify that audio is singing, intelligible, in tune, "
            "or musically correct. Listen to the complete vocal before release."
        ),
    }
