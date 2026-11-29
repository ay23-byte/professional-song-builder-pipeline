"""Song brief loading, normalization, and validation.
The schema accepts legacy single-language briefs and adds explicit song delivery.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

GENRES = {"pop", "rock", "hip-hop", "rap", "edm", "cinematic", "lofi", "ambient", "indian-fusion", "classical", "folk", "r-and-b"}
MOODS = {"uplifting", "emotional", "romantic", "dark", "energetic", "calm", "epic", "hopeful", "nostalgic", "aggressive"}
SONG_TYPES = {"vocal", "instrumental", "both"}
LYRICS_MODES = {"provided", "generate", "instrumental"}
LYRIC_ALIGNMENTS = {"word", "note"}
LANGUAGE_TAG = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


@dataclass(frozen=True)
class SongBrief:
    title: str
    genre: str = "pop"
    mood: str = "uplifting"
    language: str = "English"
    bpm: int = 100
    duration_seconds: int = 180
    key: str = "C"
    theme: str = "A new beginning"
    lyrics: str = ""
    song_type: str = "instrumental"
    languages: tuple[str, ...] = ()
    code_switching: bool = False
    lyrics_mode: str = "provided"
    vocal_style: str = "natural"
    time_signature: str = "4/4"
    lyric_alignment: str = "word"

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise TypeError("song brief must be a JSON object")
        values = {key: value for key, value in data.items() if key in cls.__dataclass_fields__}
        if "languages" in values:
            if not isinstance(values["languages"], (list, tuple)):
                raise TypeError("languages must be a list of BCP-47 language tags")
            values["languages"] = tuple(values["languages"])
        brief = cls(**values)
        brief.validate()
        return brief

    @property
    def effective_languages(self):
        if self.languages:
            return self.languages
        legacy = {"English": "en", "Hindi": "hi", "Hinglish": "hi-Latn", "multilingual": "en"}
        return (legacy.get(self.language, self.language),)

    def validate(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must not be empty")
        if self.genre not in GENRES:
            raise ValueError(f"unsupported genre: {self.genre}")
        if self.mood not in MOODS:
            raise ValueError(f"unsupported mood: {self.mood}")
        if self.song_type not in SONG_TYPES:
            raise ValueError(f"song_type must be one of: {sorted(SONG_TYPES)}")
        if self.lyrics_mode not in LYRICS_MODES:
            raise ValueError(f"lyrics_mode must be one of: {sorted(LYRICS_MODES)}")
        if self.lyric_alignment not in LYRIC_ALIGNMENTS:
            raise ValueError(f"lyric_alignment must be one of: {sorted(LYRIC_ALIGNMENTS)}")
        if not isinstance(self.bpm, int) or isinstance(self.bpm, bool) or not 50 <= self.bpm <= 200:
            raise ValueError("bpm must be an integer between 50 and 200")
        if not isinstance(self.duration_seconds, int) or isinstance(self.duration_seconds, bool):
            raise TypeError("duration_seconds must be an integer")
        if not 60 <= self.duration_seconds <= 600:
            raise ValueError("duration must be 60..600 seconds (1..10 minutes)")
        if self.key not in {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}:
            raise ValueError("key must be a supported pitch name")
        if self.time_signature not in {"2/4", "3/4", "4/4", "6/8", "12/8"}:
            raise ValueError("unsupported time_signature")
        if not self.effective_languages:
            raise ValueError("at least one language is required")
        for tag in self.effective_languages:
            if not isinstance(tag, str) or not LANGUAGE_TAG.fullmatch(tag):
                raise ValueError(f"invalid BCP-47 language tag: {tag!r}")
        if self.song_type in {"vocal", "both"} and self.lyrics_mode == "instrumental":
            raise ValueError("vocal and both song types cannot use lyrics_mode=instrumental")


def load_brief(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return SongBrief.from_dict(data)
