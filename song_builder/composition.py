"""Deterministic meter-aware song arrangement and standards-compliant MIDI export."""
import json
import math
import struct
from pathlib import Path

from .brief import SongBrief
from .grooves import groove_for_genre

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


def meter_quarter_beats(time_signature):
    """Return quarter-note beats per bar for a supported meter."""
    numerator, denominator = (int(value) for value in time_signature.split("/"))
    return numerator * 4.0 / denominator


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
    """Build a deterministic arrangement with meter-consistent event positions."""
    scale = MINOR if brief.mood in {"emotional", "dark", "nostalgic", "aggressive"} else MAJOR
    root = NOTES.index(brief.key)
    beats_per_bar = meter_quarter_beats(brief.time_signature)
    bars = max(4, math.ceil(brief.duration_seconds * brief.bpm / (60 * beats_per_bar)))
    duration = bars * beats_per_bar * 60 / brief.bpm
    chords, melody, bass, pad, drums, sections = [], [], [], [], [], []
    progression = PROGRESSIONS[brief.mood]
    groove = groove_for_genre(brief.genre)
    for bar in range(bars):
        section = _section_for_bar(bar, bars)
        sections.append({"bar": bar, "name": section})
        degree = progression[bar % len(progression)]
        triad = [scale[(degree + i) % 7] for i in (0, 2, 4)]
        chord_notes = [48 + root + note for note in triad]
        chords.append({"bar": bar, "beat": bar * beats_per_bar, "notes": chord_notes})
        beat_start = bar * beats_per_bar

        # Quarter-note lead motif; choruses lift an octave and add stronger velocity.
        for beat_index in range(math.ceil(beats_per_bar)):
            beat = beat_index
            if beat >= beats_per_bar:
                continue
            if section in {"intro", "outro"} and beat_index % 2 == 1:
                continue
            if section == "bridge" and beat_index == math.floor(beats_per_bar) - 1:
                continue
            scale_index = (degree + beat_index * 2 + (bar % 2)) % 7
            octave = 12 if section in {"chorus", "final_chorus"} else 0
            melody.append({
                "beat": beat_start + beat, "note": 72 + root + scale[scale_index] + octave,
                "duration_beats": min(0.82, beats_per_bar - beat),
                "velocity": 72 if section == "verse" else 88,
            })

        # Genre profiles use normalized bar positions, so grooves scale to all supported meters.
        for index, fraction in enumerate(groove["bass"]):
            next_fraction = groove["bass"][index + 1] if index + 1 < len(groove["bass"]) else 1.0
            bass_note = scale[degree] if index % 2 == 0 else scale[(degree + 4) % 7]
            bass_octave = 12 if index == 2 else 0
            bass.append({
                "beat": beat_start + fraction * beats_per_bar,
                "note": 36 + root + bass_note + bass_octave,
                "duration_beats": max(0.25, (next_fraction - fraction) * beats_per_bar - 0.08),
                "velocity": 88 if section in {"chorus", "final_chorus"} else 76,
            })

        pad_notes = [note + (12 if section in {"chorus", "final_chorus"} else 0) for note in chord_notes]
        pad_velocity = 54 if section in {"chorus", "final_chorus"} else 42
        if section in {"intro", "outro", "bridge"}:
            pad_velocity -= 8
        for note in pad_notes:
            pad.append({
                "beat": beat_start, "note": note,
                "duration_beats": max(0.5, beats_per_bar - 0.12), "velocity": pad_velocity,
            })

        # Section density and velocity create a controlled energy arc.
        section_scale = 0.65 if section in {"intro", "outro"} else 1.0
        if section == "bridge":
            section_scale = 0.55
        elif section in {"chorus", "final_chorus"}:
            section_scale = 1.12
        for fraction in groove["kick"]:
            if section == "bridge" and bar % 2 == 0:
                continue
            drums.append({
                "beat": beat_start + fraction * beats_per_bar,
                "kind": "kick", "velocity": round(100 * section_scale),
            })
        for fraction in groove["snare"]:
            drums.append({
                "beat": beat_start + fraction * beats_per_bar,
                "kind": "snare", "velocity": round(82 * section_scale),
            })
        hat_count = 0 if groove["hat_density"] <= 0 else round(groove["hat_subdivisions"] * beats_per_bar / 4)
        for subdivision in range(hat_count):
            if hat_count and subdivision / hat_count > groove["hat_density"]:
                continue
            if section in {"intro", "outro", "bridge"} and subdivision % 2:
                continue
            drums.append({
                "beat": beat_start + subdivision * beats_per_bar / max(1, hat_count),
                "kind": "hat",
                "velocity": round((38 if subdivision % 2 == 0 else 27) * section_scale),
            })
    return {
        "title": brief.title, "bpm": brief.bpm, "bars": bars,
        "time_signature": brief.time_signature,
        "quarter_beats_per_bar": beats_per_bar,
        "groove_profile": brief.genre,
        "duration_seconds": duration, "sections": sections, "chords": chords,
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
    """Write a type-1 multi-track MIDI with tempo and time-signature metadata."""
    ppq = 480
    tempo = round(60000000 / data["bpm"])
    numerator, denominator = (int(value) for value in data["time_signature"].split("/"))
    denominator_power = int(math.log2(denominator))
    if 2**denominator_power != denominator:
        raise ValueError("MIDI time-signature denominator must be a power of two")

    def make_track(events, include_meta=False):
        if include_meta:
            events.append((0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")))
            events.append((0, bytes([0xFF, 0x58, 0x04, numerator, denominator_power, 24, 8])))
        events.sort(key=lambda item: (item[0], item[1][0] == 0x90 if item[1] else False))
        track = bytearray()
        previous = 0
        for tick, payload in events:
            track.extend(_vlq(max(0, tick - previous)))
            track.extend(payload)
            previous = tick
        track.extend(b"\x00\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(track)) + track

    tracks = [make_track([], include_meta=True)]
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
