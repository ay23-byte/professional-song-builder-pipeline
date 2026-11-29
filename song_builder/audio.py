"""CPU instrumental renderer with layered synthesized parts and a conservative master stage.

This is an original electronic/synthesized render, not a SoundFont or recorded-instrument
substitute. A licensed SoundFont/FluidSynth adapter can be added independently later.
"""
import math
import wave
from pathlib import Path

import numpy as np


VOICE = {
    "lead": {"harmonics": (1.0, 0.24, 0.10), "attack": 0.012, "release": 0.12, "pan": 0.08},
    "bass": {"harmonics": (1.0, 0.18, 0.04), "attack": 0.025, "release": 0.10, "pan": -0.04},
    "pad": {"harmonics": (1.0, 0.42, 0.18), "attack": 0.32, "release": 0.55, "pan": 0.18},
}


def _envelope(length, sample_rate, attack, release):
    env = np.ones(length, dtype=np.float32)
    attack_n = min(length, max(1, int(attack * sample_rate)))
    release_n = min(length, max(1, int(release * sample_rate)))
    env[:attack_n] = np.linspace(0.0, 1.0, attack_n, dtype=np.float32)
    env[-release_n:] *= np.linspace(1.0, 0.0, release_n, dtype=np.float32)
    return env


def _add_tone(buffer, start, duration, note, velocity, voice, sample_rate):
    first = max(0, int(start * sample_rate))
    last = min(len(buffer), int((start + duration) * sample_rate))
    count = last - first
    if count <= 0:
        return
    profile = VOICE[voice]
    t = np.arange(count, dtype=np.float32) / sample_rate
    frequency = 440.0 * (2.0 ** ((note - 69) / 12.0))
    harmonics = profile["harmonics"]
    signal = np.zeros(count, dtype=np.float32)
    for harmonic, amplitude in enumerate(harmonics, start=1):
        signal += amplitude * np.sin(2 * math.pi * frequency * harmonic * t)
    env = _envelope(count, sample_rate, profile["attack"], profile["release"])
    gain = (velocity / 127.0) * (0.11 if voice == "pad" else 0.14)
    buffer[first:last] += signal * env * gain


def _add_drum(buffer, start, kind, velocity, sample_rate, rng):
    first = max(0, int(start * sample_rate))
    duration = {"kick": 0.22, "snare": 0.16, "hat": 0.055}[kind]
    last = min(len(buffer), first + int(duration * sample_rate))
    count = last - first
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float32) / sample_rate
    level = velocity / 127.0
    if kind == "kick":
        sweep = 95.0 - 48.0 * np.minimum(t / duration, 1.0)
        phase = 2 * math.pi * np.cumsum(sweep) / sample_rate
        sound = np.sin(phase) * np.exp(-t * 18.0)
    else:
        noise = rng.uniform(-1.0, 1.0, count).astype(np.float32)
        if kind == "snare":
            tone = np.sin(2 * math.pi * 185.0 * t) * np.exp(-t * 24.0)
            sound = (0.72 * noise + 0.28 * tone) * np.exp(-t * 22.0)
        else:
            sound = noise * np.exp(-t * 85.0)
    buffer[first:last] += sound * level * (0.12 if kind != "hat" else 0.045)


def render_instrumental_wav(arrangement, path, sample_rate=44100):
    """Render the arrangement as stereo 16-bit PCM with peak protection."""
    bpm = arrangement["bpm"]
    beat_seconds = 60.0 / bpm
    duration = float(arrangement["duration_seconds"])
    mono = np.zeros(int(math.ceil(duration * sample_rate)), dtype=np.float32)
    rng = np.random.default_rng(2026)
    tracks = arrangement["tracks"]
    for name in ("pad", "bass", "lead"):
        for event in tracks[name]:
            _add_tone(
                mono, event["beat"] * beat_seconds,
                event["duration_beats"] * beat_seconds, event["note"],
                event["velocity"], name, sample_rate,
            )
    for event in tracks["drums"]:
        _add_drum(mono, event["beat"] * beat_seconds, event["kind"],
                  event["velocity"], sample_rate, rng)

    # Gentle saturation and peak ceiling; no claim of standards-based LUFS mastering.
    mono = np.tanh(mono * 1.18).astype(np.float32)
    peak = float(np.max(np.abs(mono))) if mono.size else 0.0
    if peak > 0.89125:  # -1 dBFS
        mono *= 0.89125 / peak
    pan = np.linspace(-0.04, 0.04, len(mono), dtype=np.float32)
    stereo = np.empty((len(mono), 2), dtype=np.float32)
    stereo[:, 0] = mono * (1.0 - pan)
    stereo[:, 1] = mono * (1.0 + pan)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean(np.square(mono)))) if mono.size else 0.0
    return {
        "sample_rate": sample_rate, "channels": 2, "bit_depth": 16,
        "duration_seconds": len(mono) / sample_rate,
        "peak_dbfs": round(20 * math.log10(max(peak, 1e-9)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-9)), 2),
        "mastering_note": "Peak-limited synthesized preview; not LUFS-certified mastering.",
    }


def render_demo_wav(arrangement, path, sample_rate=22050):
    """Legacy minimal sine-wave proof renderer retained for backwards compatibility."""
    beat_seconds = 60 / arrangement["bpm"]
    duration = arrangement["bars"] * 4 * beat_seconds
    total = int(duration * sample_rate)
    samples = np.zeros(total, dtype=np.float32)
    for item in arrangement["melody"]:
        _add_tone(samples, item["beat"] * beat_seconds, beat_seconds,
                  item["note"], 55, "lead", sample_rate)
    pcm = np.clip(samples * 32767, -32768, 32767).astype("<i2")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sample_rate)
        out.writeframes(pcm.tobytes())
