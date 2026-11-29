"""CPU-safe synthesized proof renderer; not marketed as studio-quality instruments."""
import math
import wave
from array import array
from pathlib import Path


def render_demo_wav(arrangement, path, sample_rate=22050):
    beat_seconds = 60 / arrangement["bpm"]
    duration = arrangement["bars"] * 4 * beat_seconds
    total = int(duration * sample_rate)
    events = []
    for bar in arrangement["chords"]:
        for note in bar["notes"]:
            events.append((bar["bar"] * 4 * beat_seconds, note, 3 * beat_seconds, 0.08))
    for item in arrangement["melody"]:
        events.append((item["beat"] * beat_seconds, item["note"], beat_seconds, 0.045))
    samples = array("h", [0]) * total
    for start, note, length, gain in events:
        first = int(start * sample_rate)
        last = min(total, int((start + length) * sample_rate))
        freq = 440 * 2 ** ((note - 69) / 12)
        for i in range(first, last):
            t = (i - first) / sample_rate
            env = min(1, t * 18, max(0, (last - i) / (sample_rate * 0.08)))
            samples[i] = max(
                -32767,
                min(32767, samples[i] + int(math.sin(2 * math.pi * freq * t) * env * gain * 32767)),
            )
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sample_rate)
        out.writeframes(samples.tobytes())
