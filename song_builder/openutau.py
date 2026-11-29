"""OpenUtau USTX project export for real external singing synthesis.

This module creates an editable singing score. It does not synthesize or claim to render vocals.
"""
import re
from pathlib import Path

from ruamel.yaml import YAML

from .brief import SongBrief
from .composition import make_arrangement, meter_quarter_beats

TICKS_PER_BEAT = 480
USTX_VERSION = "0.9"


def _lyrics_as_entries(lyrics, alignment="word"):
    """Parse supplied lyrics into phonemizer entries or explicit note-aligned entries."""
    without_headers = re.sub(r"(?m)^\s*\[[^\]]+\]\s*$", " ", lyrics)
    if alignment == "note":
        if "|" not in without_headers:
            raise ValueError(
                "lyric_alignment='note' requires '|' separators between note entries; "
                "use '+' as an explicit sustained-syllable entry."
            )
        entries = [entry.strip() for entry in without_headers.split("|")]
        if any(not entry for entry in entries):
            raise ValueError("note-aligned lyrics contain an empty entry; remove repeated or trailing '|' separators.")
        return entries
    return re.findall(r"[^\s]+", without_headers)


def make_ustx_project(brief: SongBrief, singer_id: str, phonemizer: str):
    """Create a valid-shape USTX project dictionary from a song brief."""
    brief.validate()
    if brief.song_type not in {"vocal", "both"}:
        raise ValueError("OpenUtau export requires song_type='vocal' or 'both'.")
    if not isinstance(singer_id, str) or not singer_id.strip():
        raise ValueError("singer_id is required; use the exact singer ID from your OpenUtau voicebank.")
    if not isinstance(phonemizer, str) or not phonemizer.strip():
        raise ValueError("phonemizer is required; choose a phonemizer installed in OpenUtau.")
    if not brief.lyrics.strip():
        raise ValueError("Real singing requires supplied lyrics; no narration or placeholder lyrics are generated.")
    entries = _lyrics_as_entries(brief.lyrics, brief.lyric_alignment)
    if not entries:
        raise ValueError("No lyric entries found after removing section labels.")

    arrangement = make_arrangement(brief)
    melody = arrangement["tracks"]["lead"]
    if len(entries) > len(melody):
        raise ValueError(
            f"Brief contains {len(entries)} lyric entries but the score has {len(melody)} melody notes. "
            "Shorten lyrics or increase duration/tempo density before exporting."
        )

    notes = []
    for index, event in enumerate(melody):
        lyric = entries[index] if index < len(entries) else "+"
        notes.append({
            "position": round(event["beat"] * TICKS_PER_BEAT),
            "duration": max(60, round(event["duration_beats"] * TICKS_PER_BEAT)),
            "tone": max(0, min(127, event["note"])),
            "lyric": lyric,
            "pitch": {"data": [], "snap_first": True},
            "vibrato": {
                "length": 0, "period": 175, "depth": 0,
                "in": 10, "out": 10, "shift": 0, "drift": 0, "vol_link": 0,
            },
            "phoneme_expressions": [],
            "phoneme_overrides": [],
        })

    beats_per_bar, beat_unit = (int(value) for value in brief.time_signature.split("/"))
    duration_ticks = round(
        arrangement["bars"] * meter_quarter_beats(brief.time_signature) * TICKS_PER_BEAT
    )
    return {
        "name": brief.title,
        "ustx_version": USTX_VERSION,
        "resolution": TICKS_PER_BEAT,
        "key": 0,
        "time_signatures": [{
            "bar_position": 0, "beat_per_bar": beats_per_bar, "beat_unit": beat_unit,
        }],
        "tempos": [{"position": 0, "bpm": brief.bpm}],
        "tracks": [{
            "singer": singer_id.strip(),
            "phonemizer": phonemizer.strip(),
            "track_name": "Lead Vocal",
            "track_color": "Blue",
            "mute": False,
            "solo": False,
            "volume": 0.0,
            "voice_color_names": [],
        }],
        "voice_parts": [{
            "name": "Lead Vocal",
            "track_no": 0,
            "position": 0,
            "duration": duration_ticks,
            "notes": notes,
            "curves": [],
        }],
        "wave_parts": [],
        "expressions": {},
    }


def export_ustx(brief: SongBrief, output, singer_id: str, phonemizer: str):
    """Write a UTF-8 YAML 1.2 USTX project for OpenUtau."""
    project = make_ustx_project(brief, singer_id, phonemizer)
    target = Path(output)
    if target.suffix.lower() != ".ustx":
        raise ValueError("OpenUtau output path must end in .ustx")
    target.parent.mkdir(parents=True, exist_ok=True)
    yaml = YAML(typ="rt")
    yaml.version = (1, 2)
    yaml.allow_unicode = True
    with target.open("w", encoding="utf-8", newline="\n") as stream:
        yaml.dump(project, stream)
    return {
        "project": str(target),
        "notes": len(project["voice_parts"][0]["notes"]),
        "lyrics_tokens": len(_lyrics_as_entries(brief.lyrics, brief.lyric_alignment)),
        "lyric_alignment": brief.lyric_alignment,
        "singer_id": singer_id.strip(),
        "phonemizer": phonemizer.strip(),
        "production_status": "openutau_project_exported_not_rendered",
    }
