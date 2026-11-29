"""Preflight diagnostics for the current OpenUtau-based vocal workflow.

This checks score/lyric readiness only. It does not synthesize or render singing.
"""
from .composition import make_arrangement
from .lyrics import parse_lyric_entries


def inspect_vocal_readiness(brief):
    """Return actionable diagnostics before exporting a vocal score."""
    brief.validate()
    if brief.song_type not in {"vocal", "both"}:
        raise ValueError("Vocal preflight requires song_type='vocal' or 'both'.")

    arrangement = make_arrangement(brief)
    melody_notes = len(arrangement["tracks"]["lead"])
    warnings = []
    blockers = []
    lyric_analysis = {"language_counts": {}}
    try:
        lyric_analysis = parse_lyric_entries(brief.lyrics, brief.lyric_alignment, brief.effective_languages)
        lyric_entries = [entry["text"] for entry in lyric_analysis["entries"]]
    except ValueError as error:
        lyric_entries = []
        blockers.append(str(error))

    if not brief.lyrics.strip():
        blockers.append(
            "No lyrics are supplied. Automatic lyric generation is not implemented; "
            "provide lyrics before exporting a singing score."
        )
    if len(lyric_entries) > melody_notes:
        blockers.append(
            f"{len(lyric_entries)} lyric entries exceed {melody_notes} melody notes. "
            "Shorten the lyrics or increase note capacity before export."
        )
    if brief.lyric_alignment == "note":
        warnings.append(
            "Note-aligned entries are assigned one-to-one to melody notes. Review every "
            "syllable and '+' sustain in OpenUtau; this mode does not syllabify words."
        )
    elif len(lyric_entries) < melody_notes and lyric_entries:
        warnings.append(
            f"{melody_notes - len(lyric_entries)} melody notes will use OpenUtau's '+' "
            "extension; inspect sustained syllables and melisma manually."
        )
    if brief.code_switching or len(lyric_analysis["language_counts"]) > 1 or len(brief.effective_languages) > 1:
        warnings.append(
            "Mixed-language lyrics need phoneme-by-phoneme review; one phonemizer may "
            "not correctly pronounce every language in the same track. OpenUtau currently uses one phonemizer per track; use a genuinely multilingual phonemizer/voicebank or manual phoneme overrides."
        )
    if any(tag.lower() in {"hi", "hi-latn"} or tag.lower().startswith("hi-")
           for tag in brief.effective_languages):
        warnings.append(
            "Hindi/Hinglish pronunciation is not verified by this exporter. Confirm that "
            "your selected voicebank and phonemizer explicitly support the script and language."
        )

    return {
        "song_type": brief.song_type,
        "languages": list(brief.effective_languages),
        "lyric_alignment": brief.lyric_alignment,
        "time_signature": brief.time_signature,
        "duration_seconds": arrangement["duration_seconds"],
        "melody_note_count": melody_notes,
        "lyric_token_count": len(lyric_entries),
        "lyric_language_counts": lyric_analysis["language_counts"],
        "unassigned_melody_notes": max(0, melody_notes - len(lyric_entries)),
        "blockers": blockers,
        "warnings": warnings,
        "score_export_ready": not blockers,
        "singing_wav_synthesis": "not_available_automatically",
        "next_step": (
            "Export USTX, render a real vocal WAV in OpenUtau, then pass it to "
            "song-builder build --vocal-wav."
            if not blockers else "Resolve blockers, then run vocal preflight again."
        ),
    }
