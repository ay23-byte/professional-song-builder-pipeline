"""Phrase-aware vocal prosody diagnostics for lyric/melody alignments.

The analyzer reports likely review points; it never changes MIDI or claims to
infer definitive linguistic stress for Hindi or Hinglish.
"""
from __future__ import annotations


def _beat_strength(beat: float) -> str:
    phase = beat % 4.0
    if abs(phase) < 0.08:
        return "bar_downbeat"
    if abs(phase - round(phase)) < 0.08:
        return "quarter_beat"
    if abs((phase * 2) - round(phase * 2)) < 0.08:
        return "half_beat"
    return "offbeat"


def analyze_prosody(alignment: dict) -> dict:
    """Score phrase placement and emit transparent, non-destructive diagnostics."""
    if not isinstance(alignment, dict) or not isinstance(alignment.get("lines"), list):
        raise ValueError("alignment must contain a lines list")
    lines = []
    warnings = []
    all_assignments = []
    for line in alignment["lines"]:
        assignments = line.get("assignments", [])
        if not isinstance(assignments, list):
            raise ValueError("each alignment line must contain assignments")
        reviewed = []
        for item in assignments:
            beat = float(item["beat"])
            duration = float(item["duration_beats"])
            syllable_index = int(item.get("syllable_index", 0))
            language = str(item.get("language", "unknown"))
            # Only a conservative Latin-script first-syllable heuristic is offered.
            stress_hint = (
                "possible_primary_stress"
                if language in {"en", "hi-Latn"} and syllable_index == 0
                else "unknown"
            )
            strength = _beat_strength(beat)
            record = {
                "word": item.get("word"),
                "syllable": item.get("syllable"),
                "language": language,
                "beat": beat,
                "duration_beats": duration,
                "beat_strength": strength,
                "stress_hint": stress_hint,
                "midi_note": item.get("midi_note"),
            }
            if stress_hint == "possible_primary_stress" and strength == "offbeat":
                record["review"] = "possible_stressed_syllable_on_weak_position"
                warnings.append({
                    "line": line.get("line"),
                    "word": item.get("word"),
                    "syllable": item.get("syllable"),
                    "reason": record["review"],
                })
            reviewed.append(record)
            all_assignments.append(record)
        line_warnings = []
        if reviewed and reviewed[-1]["duration_beats"] < 0.5:
            line_warnings.append("phrase_ending_note_is_short")
            warnings.append({
                "line": line.get("line"),
                "reason": "phrase_ending_note_is_short",
            })
        lines.append({
            "line": line.get("line"),
            "section": line.get("section"),
            "syllable_count": len(reviewed),
            "assignments": reviewed,
            "warnings": line_warnings,
        })
    return {
        "schema_version": 1,
        "engine": "phrase_aware_prosody_diagnostics_v1",
        "status": "diagnostics_only",
        "summary": {
            "lines_analyzed": len(lines),
            "syllables_analyzed": len(all_assignments),
            "possible_stress_placement_warnings": sum(
                item.get("reason") == "possible_stressed_syllable_on_weak_position"
                for item in warnings
            ),
            "phrase_ending_warnings": sum(
                item.get("reason") == "phrase_ending_note_is_short"
                for item in warnings
            ),
            "human_review_required": bool(warnings),
        },
        "lines": lines,
        "warnings": warnings,
        "limitations": [
            "English and Latin-script Hindi stress hints are conservative heuristics, not dictionary stress.",
            "Hindi Devanagari lexical stress and natural prosody are not inferred.",
            "Beat strength is a metrical estimate and does not account for syncopation, melody, harmony, or genre.",
            "The report does not change note pitches, durations, rests, lyrics, or MIDI.",
            "A native speaker and an actual sung render are required to judge natural phrasing and pronunciation.",
        ],
    }
