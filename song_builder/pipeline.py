"""End-to-end offline instrumental package builder."""
import json
import shutil
import subprocess
from pathlib import Path

from .audio import render_instrumental_wav
from .composition import make_arrangement, save_arrangement, write_midi


def build_song(brief, output):
    brief.validate()
    if brief.song_type in {"vocal", "both"}:
        raise NotImplementedError(
            "This release renders instrumentals only. Vocal synthesis is not available yet; "
            "choose song_type='instrumental' until the singing engine is integrated."
        )
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    arrangement = make_arrangement(brief)
    save_arrangement(arrangement, out / "arrangement.json")
    write_midi(arrangement, out / "arrangement.mid")
    audio_report = render_instrumental_wav(arrangement, out / "instrumental.wav", midi_path=out / "arrangement.mid")
    (out / "lyrics.txt").write_text(
        "[Instrumental]\nNo vocal track was generated.\n", encoding="utf-8"
    )
    metadata = {
        "title": brief.title,
        "genre": brief.genre,
        "mood": brief.mood,
        "language": brief.language,
        "languages": list(brief.effective_languages),
        "song_type": brief.song_type,
        "bpm": brief.bpm,
        "key": brief.key,
        "duration_requested_seconds": brief.duration_seconds,
        "duration_rendered_seconds": audio_report["duration_seconds"],
        "sections": arrangement["sections"],
        "audio_render": audio_report,
        "production_status": "synthesized_instrumental_preview",
        "limitations": [
            "Uses original CPU-synthesized tones, not recorded instruments or a SoundFont.",
            "Peak protection is provided; LUFS-certified mastering is not.",
            "No singing or vocal track is generated.",
        ],
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(out / "instrumental.wav"),
                "-codec:a", "libmp3lame", "-q:a", "2",
                str(out / "instrumental.mp3"),
            ],
            check=True, capture_output=True,
        )
    return {
        "output": str(out),
        "files": sorted(path.name for path in out.iterdir()),
        "duration_seconds": audio_report["duration_seconds"],
        "production_status": metadata["production_status"],
    }
