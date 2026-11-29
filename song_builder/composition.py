"""Deterministic full-song arrangement and standards-compliant MIDI export."""
import json
import math
import struct
from pathlib import Path

from .brief import SongBrief

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
PROGRESSIONS = {
    "uplifting": [0, 4, 5, 3], "emotional": [5, 3, 0, 4],
    "romantic": [0, 5, 3, 4], "dark": [0, 5, 2, 6],
    "energetic": [0, 5, 3, 4], "calm": [0, 3, 0, 4],
    "epic": [0, 5, 3, 4], "hopeful": [0, 4, 5, 3],
    "nostalgic": [0, 5, 3, 4], "aggressive": [0, 5, 2, 6],
}


def _section_for_bar(bar, bars):
    """Return a repeatable pop/cinematic form scaled to the requested length."""
    points = [
        (0.00, "intro"), (0.12, "verse"), (0.30, "chorus"),
        (0.48, "verse"), (0.66, "chorus"), (0.82, "bridge"),
        (0.90, "final_chorus"), (0.97, "outro"),
    ]
    if bar == bars - 1:
        return "outro"
    fraction = bar / max(1, bars)
    section = "intro"
    for threshold, name in points:
        if fraction >= threshold:
            section = name
    return section


def make_arrangement(brief: SongBrief):
    """Build a deterministic arrangement with named sections and instrument parts."""
    scale = MINOR if brief.mood in {"emotional", "dark", "nostalgic", "aggressive"} else MAJOR
    root = NOTES.index(brief.key)
    bars = max(4, math.ceil(brief.duration_seconds * brief.bpm / 240))
    chords, melody, bass, pad, drums, sections = [], [], [], [], [], []
    progression = PROGRESSIONS[brief.mood]
    for bar in range(bars):
        section = _section_for_bar(bar, bars)
        sections.append({"bar": bar, "name": section})
        degree = progression[bar % len(progression)]
        triad = [scale[(degree + i) % 7] for i in (0, 2, 4)]
        chord_notes = [48 + root + note for note in triad]
        chords.append({"bar": bar, "notes": chord_notes})
        beat_start = bar * 4

        # Lead motif: sparse in verses, fuller in choruses, with a clear phrase contour.
        for beat in range(4):
            if section in {"intro", "outro"} and beat in {1, 3}:
                continue
            if section == "bridge" and beat == 3:
                continue
            scale_index = (degree + beat * 2 + (bar % 2)) % 7
            octave = 12 if section in {"chorus", "final_chorus"} else 0
            melody.append({
                "beat": beat_start + beat, "note": 72 + root + scale[scale_index] + octave,
                "duration_beats": 0.82, "velocity": 72 if section == "verse" else 88,
            })

        # Bass roots and fifths establish pulse and harmonic movement.
        bass.append({"beat": beat_start, "note": 36 + root + scale[degree], "duration_beats": 1.8, "velocity": 86})
        bass.append({"beat": beat_start + 2, "note": 36 + root + scale[(degree + 4) % 7], "duration_beats": 1.5, "velocity": 72})

        # Sustained chord bed; choruses are voiced slightly higher.
        pad_notes = [note + (12 if section in {"chorus", "final_chorus"} else 0) for note in chord_notes]
        for note in pad_notes:
            pad.append({"beat": beat_start, "note": note, "duration_beats": 3.8, "velocity": 48})

        # Simple kick/snare/hat groove; the bridge drops the kick on alternate bars.
        if not (section == "bridge" and bar % 2 == 0):
            drums.append({"beat": beat_start, "kind": "kick", "velocity": 100})
        drums.append({"beat": beat_start + 2, "kind": "snare", "velocity": 82})
        for beat in range(4):
            drums.append({"beat": beat_start + beat, "kind": "hat", "velocity": 38})
    return {
        "title": brief.title, "bpm": brief.bpm, "bars": bars,
        "duration_seconds": bars * 240 / brief.bpm,
        "sections": sections, "chords": chords,
        "tracks": {"lead": melody, "bass": bass, "pad": pad, "drums": drums},
        "melody": melody,
    }


def _vlq(value):
    out = [value & 127]
    value >>= 7
    while value:
        out.insert(0, (value & 127) | 128)
        value >>= 7
    return bytes(out)


def write_midi(data, path):
    """Write a type-1 multi-track MIDI file for DAW editing."""
    ppq = 480
    tempo = round(60000000 / data["bpm"])

    def make_track(events, include_tempo=False):
        if include_tempo:
            events.append((0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")))
        events.sort(key=lambda item: (item[0], item[1][0] == 0x90 if item[1] else False))
        track = bytearray()
        previous = 0
        for tick, payload in events:
            track.extend(_vlq(max(0, tick - previous)))
            track.extend(payload)
            previous = tick
        track.extend(b"\x00\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(track)) + track

    tracks = [make_track([], include_tempo=True)]
    instruments = [("lead", 80), ("bass", 38), ("pad", 89)]
    for name, program in instruments:
        events = [(0, bytes([0xC0, program]))]
        for item in data["tracks"][name]:
            start = round(item["beat"] * ppq)
            end = round((item["beat"] + item["duration_beats"]) * ppq)
            note = max(0, min(127, item["note"]))
            velocity = max(1, min(127, item["velocity"]))
            events.extend([(start, bytes([0x90, note, velocity])), (end, bytes([0x80, note, 0]))])
        tracks.append(make_track(events))
    drum_events = []
    drum_map = {"kick": 36, "snare": 38, "hat": 42}
    for item in data["tracks"]["drums"]:
        start = round(item["beat"] * ppq)
        note = drum_map[item["kind"]]
        drum_events.extend([(start, bytes([0x99, note, item["velocity"]])),
                            (start + 120, bytes([0x89, note, 0]))])
    tracks.append(make_track(drum_events))
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(header + b"".join(tracks))


def save_arrangement(data, path):
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
