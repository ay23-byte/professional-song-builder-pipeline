"""OpenUtau USTX project export for real external singing synthesis.

This module creates an editable singing score. It does not synthesize or claim to render vocals.
"""
import re
from pathlib import Path

from ruamel.yaml import YAML

from .brief import SongBrief
from .composition import make_arrangement, meter_quarter_beats
from .lyrics import parse_lyric_entries

TICKS_PER_BEAT = 480
USTX_VERSION = "0.9"


def _lyrics_as_entries(lyrics, alignment="word", languages=("en",)):
    """Return clean lyric entries with inline language markers removed."""
    parsed = parse_lyric_entries(lyrics, alignment, languages)
    if alignment == "note" and "|" not in re.sub(r"(?m)^\\s*\\[[^\\]]+\\]\\s*$", " ", lyrics):
        raise ValueError(
            "lyric_alignment='note' requires '|' separators between note entries; "
            "use '+' as an explicit sustained-syllable entry."
        )
    return [entry["text"] for entry in parsed["entries"]]

