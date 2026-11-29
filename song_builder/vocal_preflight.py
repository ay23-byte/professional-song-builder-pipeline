"""Preflight diagnostics for the current OpenUtau-based vocal workflow.

This checks score/lyric readiness only. It does not synthesize or render singing.
"""
from .composition import make_arrangement
from .openutau import _lyrics_as_words


def inspect_vocal_readiness(brief):
    """Return actionable diagnostics before exporting a vocal score."""
    brief.validate()
    if brief.song_type not in {"vocal", "both"}:
        raise ValueError("Vocal preflight requires song_type='vocal' or 'both'.")

    arrangement = make_arrangement(brief)
    melody_notes = len(arrangement["tracks"]["lead"])
    lyric_tokens = _lyrics_as_words(brief.lyrics)
    warnings = []
    blockers = []

    if not brief.lyrics.strip():
        blockers.append(
            "No lyrics are supplied. Automatic lyric generation is not implemented; "
            "provide lyrics before exporting a singing score."
        )
    if len(lyric_tokens) > melody_notes:
        blockers.append(
            f"{len(lyric_tokens)} lyric tokens exceed {melody_notes} melody notes. "
            "Shorten the lyrics or increase note capacity before export."
        )
    if len(lyric_tokens) < melody_notes and lyric_tokens:
        warnings.append(
            f"{melody_notes - len(lyric_tokens)} melody notes will use OpenUtau's '+' "
            "extension; inspect sustained syllables and melisma manually."
        )
    if brief.code_switching or len(brief.effective_languages) > 1:
        warnings.append(
            "Mixed-language lyrics need phoneme-by-phoneme review; one phonemizer may "
            "not correctly pronounce every language in the same track."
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
        "time_signature": brief.time_signature,
        "duration_seconds": arrangement["duration_seconds"],
        "melody_note_count": melody_notes,
        "lyric_token_count": len(lyric_tokens),
        "unassigned_melody_notes": max(0, melody_notes - len(lyric_tokens)),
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
