"""Create a self-contained OpenUtau vocal-render handoff bundle.

This prepares score and reference assets; it does not launch OpenUtau or render audio.
"""
from __future__ import annotations

import json
from pathlib import Path

from .composition import make_arrangement, save_arrangement, write_midi
from .openutau import export_ustx
from .pronunciation import inspect_pronunciation_coverage


def prepare_openutau_bundle(
    brief, output, singer_id=None, phonemizer=None,
    language_singers=None, language_phonemizers=None, lexicon_path=None,
    singer_profile_metadata=None,
):
    """Write USTX, MIDI, arrangement, lyrics, manifest and human render checklist."""
    brief.validate()
    target = Path(output)
    target.mkdir(parents=True, exist_ok=True)

    ustx_path = target / "song.ustx"
    export_report = export_ustx(
        brief, ustx_path, singer_id, phonemizer, language_singers, language_phonemizers
    )
    arrangement = make_arrangement(brief)
    arrangement_path = target / "arrangement.json"
    midi_path = target / "arrangement.mid"
    lyrics_path = target / "lyrics.txt"
    save_arrangement(arrangement, arrangement_path)
    write_midi(arrangement, midi_path)
    lyrics_path.write_text(brief.lyrics, encoding="utf-8")

    language_singers = dict(language_singers or {})
    language_phonemizers = dict(language_phonemizers or {})
    if len(brief.effective_languages) == 1:
        language_singers.setdefault(brief.effective_languages[0], singer_id)
        language_phonemizers.setdefault(brief.effective_languages[0], phonemizer)

    pronunciation = (
        inspect_pronunciation_coverage(brief, lexicon_path) if lexicon_path else None
    )
    manifest = {
        "bundle_version": 1,
        "title": brief.title,
        "song_type": brief.song_type,
        "requested_languages": list(brief.effective_languages),
        "code_switching": brief.code_switching,
        "bpm": brief.bpm,
        "key": brief.key,
        "time_signature": brief.time_signature,
        "expected_duration_seconds": arrangement["duration_seconds"],
        "ustx_project": ustx_path.name,
        "arrangement_reference_midi": midi_path.name,
        "arrangement_json": arrangement_path.name,
        "source_lyrics": lyrics_path.name,
        "singer_profile": singer_profile_metadata,
        "tracks": [
            {
                "language": language,
                "track_name": f"Lead Vocal ({language})",
                "singer_id": language_singers.get(language),
                "phonemizer": language_phonemizers.get(language),
            }
            for language in export_report["languages"]
        ],
        "pronunciation_lexicon_check": pronunciation,
        "render_output_requirements": {
            "container": "WAV",
            "codec": "PCM signed 16-bit little-endian",
            "sample_rate_hz": 44100,
            "channels": "mono or stereo",
            "expected_duration_seconds": arrangement["duration_seconds"],
        },
        "rendering_status": "prepared_not_rendered",
        "limitations": [
            "This bundle does not install voicebanks, phonemizers, or OpenUtau.",
            "The USTX project is a score handoff; a compatible local voicebank is required to synthesize singing.",
            "Language track separation does not prove that the selected voicebank or phonemizer supports that language.",
            "Pronunciation lexicon coverage is exact lookup only and does not inject phoneme overrides.",
            "A real WAV must be exported from OpenUtau, checked, and auditioned before it is considered complete.",
        ],
    }
    manifest_path = target / "render-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    checklist = f"""# OpenUtau render handoff: {brief.title}

## Files
- `song.ustx`: vocal score with one track per lyric language
- `arrangement.mid`: reference MIDI for the generated arrangement
- `arrangement.json`: detailed arrangement and beat positions
- `lyrics.txt`: original lyrics including language markers
- `render-manifest.json`: singer/phonemizer mapping and output requirements

## Before rendering
1. Open `song.ustx` in OpenUtau.
2. Confirm each track has the intended singer and phonemizer installed locally.
3. Check phonemization in the piano roll; correct unsupported words and aliases manually.
4. Audition a short phrase from every language track, especially language transitions.
5. Confirm the melody, note timing, consonants, and sustained notes.
6. Render the complete vocal to 44.1 kHz, 16-bit PCM WAV.

## After rendering
Run:

```bash
song-builder vocal-audio-check --wav path/to/rendered-vocal.wav --expected-duration {arrangement["duration_seconds"]:.3f}
```

Then assemble it with the original song brief:

```bash
song-builder build --brief path/to/brief.json --output output/song --vocal-wav path/to/rendered-vocal.wav
```

## Important
This is a render handoff, not an automatic render. The bundle does not contain a voicebank and
does not claim that Hindi or Hinglish pronunciation works with the selected bank. Signal checks
cannot verify singing or intelligibility. Listen to the complete rendered vocal before release.
"""
    checklist_path = target / "RENDER_CHECKLIST.md"
    checklist_path.write_text(checklist, encoding="utf-8")

    return {
        "output": str(target),
        "files": sorted(path.name for path in target.iterdir() if path.is_file()),
        "track_count": export_report["tracks"],
        "languages": export_report["languages"],
        "duration_seconds": arrangement["duration_seconds"],
        "pronunciation_coverage": pronunciation["status"] if pronunciation else "not_requested",
        "rendering_status": "prepared_not_rendered",
    }
