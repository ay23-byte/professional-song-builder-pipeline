"""End-to-end offline song package builder."""
import json
import shutil
import subprocess
from pathlib import Path

from .audio import render_instrumental_wav
from .composition import make_arrangement, save_arrangement, write_midi
from .lyric_alignment import align_lyrics_to_melody
from .mastering import master_wav
from .mixing import assemble_vocal_mix, preserve_vocal_stem
from .prosody import analyze_prosody
from .singing_backend import render_with_external_backend
from .vocal_audio_qa import inspect_vocal_audio


def build_song(brief, output, vocal_wav=None, singing_renderer=None,
               renderer_timeout=3600):
    brief.validate()
    if vocal_wav and singing_renderer:
        raise ValueError("choose either --vocal-wav or --singing-renderer, not both")
    if brief.song_type in {"vocal", "both"} and not vocal_wav and not singing_renderer:
        raise ValueError(
            "A real rendered vocal WAV is required for song_type='vocal' or 'both'. "
            "Pass --vocal-wav or configure --singing-renderer. "
            "No speech TTS or synthetic placeholder will be substituted."
        )
    if (vocal_wav or singing_renderer) and brief.song_type == "instrumental":
        raise ValueError("vocal input or singing renderer cannot be supplied for song_type='instrumental'")

    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    arrangement = make_arrangement(brief)
    arrangement_path = out / "arrangement.json"
    midi_path = out / "arrangement.mid"
    lyrics_path = out / "lyrics.txt"
    save_arrangement(arrangement, arrangement_path)
    write_midi(arrangement, midi_path)
    lyric_alignment = None
    prosody_report = None
    if brief.song_type in {"vocal", "both"} and brief.lyrics.strip():
        lyric_alignment = align_lyrics_to_melody(
            brief.lyrics, arrangement, brief.effective_languages
        )
        (out / "lyric_alignment.json").write_text(
            json.dumps(lyric_alignment, ensure_ascii=False, indent=2) + "\\n",
            encoding="utf-8",
        )
        prosody_report = analyze_prosody(lyric_alignment)
        (out / "prosody_report.json").write_text(
            json.dumps(prosody_report, ensure_ascii=False, indent=2) + "\\\\n",
            encoding="utf-8",
        )
    audio_report = render_instrumental_wav(
        arrangement, out / "instrumental.wav", midi_path=midi_path
    )
    lyrics_path.write_text(
        brief.lyrics if brief.lyrics else "[Instrumental]\nNo lyrics supplied.\n",
        encoding="utf-8",
    )

    vocal_report = None
    vocal_audio_quality = None
    if singing_renderer:
        vocal_report = render_with_external_backend(
            singing_renderer, brief, arrangement_path, midi_path, lyrics_path,
            out / "renderer-vocal.wav", out / "singing-render-manifest.json",
            timeout_seconds=renderer_timeout,
        )
        vocal_wav = out / "renderer-vocal.wav"

    production_status = "synthesized_instrumental_preview"
    master_report = None
    if vocal_wav:
        vocal_source = Path(vocal_wav)
        if not vocal_source.is_file():
            raise FileNotFoundError(f"rendered vocal WAV not found: {vocal_source}")
        vocal_audio_quality = inspect_vocal_audio(
            vocal_source, expected_duration_seconds=audio_report["duration_seconds"]
        )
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
        production_status = (
            "assembled_with_external_singing_renderer"
            if singing_renderer else "assembled_with_user_rendered_vocal"
        )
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
        "singing_render": vocal_report,
        "lyric_alignment": lyric_alignment,
        "prosody_diagnostics": prosody_report,
        "vocal_audio_quality": vocal_audio_quality,
        "vocal_mix": master_report.get("mix") if master_report and "mix" in master_report else None,
        "mastering": master_report.get("mastering") if master_report else None,
        "production_status": production_status,
        "limitations": [
            "The instrumental renderer is a synthesized preview unless a licensed SoundFont is configured.",
            "An external singing renderer is user-installed and must independently support the requested language and score format.",
            "Lyric alignment uses heuristic syllable estimates and does not generate phonemes or alter MIDI notes.",
            "Prosody diagnostics are heuristic review prompts; they do not optimize or modify the melody.",
            "A rendered vocal WAV is preserved unchanged as a separate stem.",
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
