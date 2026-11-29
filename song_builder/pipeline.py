"""End-to-end offline song package builder."""
import json
import shutil
import subprocess
from pathlib import Path

from .audio import render_demo_wav
from .composition import make_arrangement, save_arrangement, write_midi


def build_song(brief, output):
    brief.validate()
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    data = make_arrangement(brief)
    save_arrangement(data, out / "arrangement.json")
    write_midi(data, out / "arrangement.mid")
    render_demo_wav(data, out / "instrumental-demo.wav")
    (out / "lyrics.txt").write_text(
        brief.lyrics or f"[Verse 1]\n{brief.theme}\n\n[Chorus]\n{brief.title}", encoding="utf-8"
    )
    metadata = {
        "title": brief.title,
        "genre": brief.genre,
        "mood": brief.mood,
        "language": brief.language,
        "bpm": brief.bpm,
        "duration_seconds": brief.duration_seconds,
        "audio_note": "CPU fallback synthesizer proof; not a finished vocal master.",
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(out / "instrumental-demo.wav"),
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "3",
                str(out / "instrumental-demo.mp3"),
            ],
            check=True,
            capture_output=True,
        )
    return {"output": str(out), "files": sorted(p.name for p in out.iterdir())}
