"""Meter-aware phrase prosody diagnostics for lyric/melody alignments.

The analyzer reports likely review points; it never changes MIDI or claims to
infer definitive linguistic stress for Hindi or Hinglish.
"""
from __future__ import annotations


def _meter_quarter_beats(time_signature: str) -> float:
    try:
        numerator, denominator = (int(value) for value in time_signature.split("/"))
        if f"{numerator}/{denominator}" not in {"2/4", "3/4", "4/4", "6/8", "12/8"}:
            raise ValueError
        return numerator * 4.0 / denominator
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("time_signature must be a valid numerator/denominator") from exc


def _beat_strength(beat: float, time_signature: str = "4/4") -> str:
    """Classify a beat using the actual bar length and compound-meter grouping."""
    bar_beats = _meter_quarter_beats(time_signature)
    phase = beat % bar_beats
    if abs(phase) < 0.08 or abs(phase - bar_beats) < 0.08:
        return "bar_downbeat"
    numerator, denominator = (int(value) for value in time_signature.split("/"))
    if denominator == 8 and numerator in {6, 12}:
        # Compound meters group eighth notes in threes: dotted-quarter pulses.
        group = 1.5
        if abs((phase / group) - round(phase / group)) < 0.08:
            return "compound_group_beat"
    elif time_signature == "3/4" and abs(phase - 1.5) < 0.08:
        return "secondary_strong_beat"
    elif time_signature == "4/4" and abs(phase - 2.0) < 0.08:
        return "secondary_strong_beat"
    if abs(phase - round(phase)) < 0.08:
        return "quarter_beat"
    if abs((phase * 2) - round(phase * 2)) < 0.08:
        return "half_beat"
    return "offbeat"


def analyze_prosody(alignment: dict) -> dict:
    """Score phrase placement and emit transparent, non-destructive diagnostics."""
    if not isinstance(alignment, dict) or not isinstance(alignment.get("lines"), list):
        raise TypeError("alignment must contain a lines list")
    time_signature = alignment.get("time_signature", "4/4")
    bar_beats = _meter_quarter_beats(time_signature)
    lines = []
    warnings = []
    all_assignments = []
    for line in alignment["lines"]:
        assignments = line.get("assignments", [])
        if not isinstance(assignments, list):
            raise TypeError("each alignment line must contain assignments")
        reviewed = []
        for item in assignments:
            beat = float(item["beat"])
            duration = float(item["duration_beats"])
            language = str(item.get("language", "unknown"))
            stress_hint = (
                "explicit_primary_stress"
                if language in {"en", "hi-Latn"} and item.get("is_stressed") is True
                else "unknown"
            )
            strength = _beat_strength(beat, time_signature)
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
            if stress_hint == "explicit_primary_stress" and strength == "offbeat":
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
        "engine": "meter_aware_prosody_diagnostics_v2",
        "status": "diagnostics_only",
        "time_signature": time_signature,
        "quarter_beats_per_bar": bar_beats,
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
            "Stress warnings are emitted only when explicit is_stressed annotations are supplied; lexical stress is never guessed.",
            "Hindi Devanagari lexical stress and natural prosody are not inferred.",
            "Meter grouping is a simplified metrical estimate and does not account for syncopation, melody, harmony, or genre.",
            "The report does not change note pitches, durations, rests, lyrics, or MIDI.",
            "A native speaker and an actual sung render are required to judge natural phrasing and pronunciation.",
        ],
    }
