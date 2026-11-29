"""End-to-end offline song package builder."""
import json
import shutil
import subprocess
from pathlib import Path

from .audio import render_instrumental_wav
from .composition import make_arrangement, save_arrangement, write_midi
from .mixing import assemble_vocal_mix, preserve_vocal_stem
from .mastering import master_wav


def build_song(brief, output, vocal_wav=None):
    brief.validate()
    if brief.song_type in {"vocal", "both"} and not vocal_wav:
        raise ValueError(
            "A real rendered vocal WAV is required for song_type='vocal' or 'both'. "
            "Render the exported OpenUtau project, then pass --vocal-wav. "
            "No speech TTS or synthetic placeholder will be substituted."
        )
    if vocal_wav and brief.song_type == "instrumental":
        raise ValueError("vocal_wav cannot be supplied for song_type='instrumental'")

    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    arrangement = make_arrangement(brief)
    save_arrangement(arrangement, out / "arrangement.json")
    write_midi(arrangement, out / "arrangement.mid")
    audio_report = render_instrumental_wav(
        arrangement, out / "instrumental.wav", midi_path=out / "arrangement.mid"
    )
    (out / "lyrics.txt").write_text(
        brief.lyrics if brief.lyrics else "[Instrumental]\nNo lyrics supplied.\n",
        encoding="utf-8",
    )

    production_status = "synthesized_instrumental_preview"
    master_report = None
    if vocal_wav:
        vocal_source = Path(vocal_wav)
        if not vocal_source.is_file():
            raise FileNotFoundError(f"rendered vocal WAV not found: {vocal_source}")
        preserve_vocal_stem(vocal_source, out / "vocal.wav")
        premaster_path = out / ".premaster.wav"
        mix_report = assemble_vocal_mix(
            out / "instrumental.wav", out / "vocal.wav", premaster_path
        )
        master_report = {
            "mix": mix_report,
            "mastering": master_wav(premaster_path, out / "master.wav"),
        }
        premaster_path.unlink(missing_ok=True)
        production_status = "assembled_with_user_rendered_vocal"
    elif brief.song_type == "instrumental":
        master_report = {"mastering": master_wav(out / "instrumental.wav", out / "master.wav")}

    metadata = {
        "title": brief.title,
        "genre": brief.genre,
        "mood": brief.mood,
        "language": brief.language,
        "languages": list(brief.effective_languages),
        "code_switching": brief.code_switching,
        "song_type": brief.song_type,
        "bpm": brief.bpm,
        "key": brief.key,
        "duration_requested_seconds": brief.duration_seconds,
        "duration_rendered_seconds": audio_report["duration_seconds"],
        "sections": arrangement["sections"],
        "audio_render": audio_report,
        "vocal_mix": master_report.get("mix") if master_report and "mix" in master_report else None,
        "mastering": master_report.get("mastering") if master_report else None,
        "production_status": production_status,
        "limitations": [
            "The instrumental renderer is a synthesized preview unless a licensed SoundFont is configured.",
            "A supplied vocal WAV is preserved unchanged as a separate stem.",
            "Two-pass FFmpeg loudnorm is applied when FFmpeg is installed; otherwise the premaster is copied unchanged.",
            "Loudness normalization does not replace creative EQ, de-essing, vocal compression, tuning, timing, or listening review.",
        ],
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(out / "master.wav"),
                "-codec:a", "libmp3lame", "-q:a", "2", str(out / "master.mp3"),
            ],
            check=True, capture_output=True,
        )
    return {
        "output": str(out),
        "files": sorted(path.name for path in out.iterdir()),
        "duration_seconds": audio_report["duration_seconds"],
        "production_status": production_status,
    }
