"""Song brief loading and validation."""
import json
from dataclasses import dataclass
from pathlib import Path

GENRES = {"pop", "rock", "hip-hop", "rap", "edm", "cinematic", "lofi", "ambient", "indian-fusion", "classical"}
LANGUAGES = {"English", "Hindi", "Hinglish", "multilingual"}
MOODS = {"uplifting", "emotional", "romantic", "dark", "energetic", "calm", "epic", "hopeful"}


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

    @classmethod
    def from_dict(cls, data):
        brief = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        brief.validate()
        return brief

    def validate(self):
        if not self.title.strip():
            raise ValueError("title must not be empty")
        if self.genre not in GENRES:
            raise ValueError(f"unsupported genre: {self.genre}")
        if self.language not in LANGUAGES:
            raise ValueError(f"unsupported language: {self.language}")
        if self.mood not in MOODS:
            raise ValueError(f"unsupported mood: {self.mood}")
        if not 50 <= self.bpm <= 200:
            raise ValueError("bpm must be between 50 and 200")
        if not 15 <= self.duration_seconds <= 600:
            raise ValueError("duration must be 15..600 seconds")
        if self.key not in {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}:
            raise ValueError("key must be a supported pitch name")


def load_brief(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("song brief must be a JSON object")
    return SongBrief.from_dict(data)
