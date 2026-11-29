"""Deterministic lyric-to-melody mapping with script-aware syllable estimates.

This is a score-planning aid, not a phonemizer or a guarantee of natural prosody.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .lyrics import parse_lyric_entries

LATIN_VOWELS = set("aeiouy")
DEVANAGARI_VOWELS = set("अआइईउऊऋॠऌॡएऐओऔ")
DEVANAGARI_MATRAS = set("ािीुूृॄॅेैॉोौ")
DEVANAGARI_CONSONANTS = set(
    "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळक़ख़ग़ज़ड़ढ़फ़"
)
VIRAMA = "्"


def _latin_syllables(word: str) -> list[str]:
    """Approximate Latin-script syllables by vowel nuclei; preserve punctuation."""
    chars = list(word)
    nuclei = [i for i, char in enumerate(chars) if char.lower() in LATIN_VOWELS]
    if not nuclei:
        return [word]
    groups = []
    start = 0
    for index, nucleus in enumerate(nuclei):
        next_nucleus = nuclei[index + 1] if index + 1 < len(nuclei) else len(chars)
        if index + 1 < len(nuclei):
            # Keep the final consonant before the next vowel with the next onset.
            boundary = max(nucleus + 1, next_nucleus - 1)
        else:
            boundary = len(chars)
        groups.append("".join(chars[start:boundary]))
        start = boundary
    if start < len(chars):
        groups[-1] += "".join(chars[start:])
    return [part for part in groups if part] or [word]


def _devanagari_syllables(word: str) -> list[str]:
    """Approximate akshara-like units using consonant clusters and vowel signs."""
    units = []
    current = ""
    chars = list(word)
    i = 0
    while i < len(chars):
        char = chars[i]
        current += char
        if char in DEVANAGARI_CONSONANTS:
            i += 1
            while i < len(chars) and chars[i] == VIRAMA:
                current += chars[i]
                i += 1
                if i < len(chars):
                    current += chars[i]
                    i += 1
            if i < len(chars) and chars[i] in DEVANAGARI_MATRAS:
                current += chars[i]
                i += 1
                units.append(current)
                current = ""
            elif not current.endswith(VIRAMA):
                units.append(current)
                current = ""
            continue
        if char in DEVANAGARI_VOWELS:
            units.append(current)
            current = ""
        i += 1
    if current:
        if units:
            units[-1] += current
        else:
            units.append(current)
    return units or [word]


def syllabify_word(word: str, language: str) -> list[str]:
    """Return conservative, approximate syllable units for a lyric word."""
    if not word:
        return []
    if any("\u0900" <= char <= "\u097f" for char in word):
        return _devanagari_syllables(word)
    return _latin_syllables(word)


def _lyric_lines(text: str, languages: tuple[str, ...]) -> list[dict]:
    current_section = "Unsectioned"
    active_language = None
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading = re.fullmatch(r"\[([^\]]+)\]", line)
        if heading:
            current_section = heading.group(1)
            continue
        # Language markers may change mid-line. Tokenize each span independently.
        spans = re.split(r"(\{[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*\})", line)
        words = []
        for span in spans:
            marker = re.fullmatch(r"\{([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\}", span)
            if marker:
                active_language = marker.group(1)
                continue
            if not span.strip():
                continue
            parsed = parse_lyric_entries(span, alignment="word", languages=languages)
            for entry in parsed["entries"]:
                language = active_language or entry["language"]
                for word in re.findall(r"[^\s]+", entry["text"]):
                    syllables = syllabify_word(word, language)
                    for syllable_index, syllable in enumerate(syllables):
                        words.append({
                            "word": word, "syllable": syllable,
                            "syllable_index": syllable_index,
                            "syllables_in_word": len(syllables),
                            "language": language,
                        })
        if words:
            lines.append({"section": current_section, "text": line, "syllables": words})
    return lines


def align_lyrics_to_melody(
    lyrics: str, arrangement: dict, languages: tuple[str, ...] = ("en",)
) -> dict:
    """Map estimated lyric syllables sequentially onto available melody note events."""
    if not isinstance(lyrics, str) or not lyrics.strip():
        raise ValueError("lyrics must be non-empty text")
    tracks = arrangement.get("tracks")
    melody = tracks.get("lead") if isinstance(tracks, dict) else None
    if not isinstance(melody, list) or not melody:
        raise ValueError("arrangement must contain a non-empty lead melody track")
    lines = _lyric_lines(lyrics, languages)
    if not lines:
        raise ValueError("no lyric syllables could be extracted")
    notes = sorted(melody, key=lambda item: (item["beat"], item["note"]))
    note_index = 0
    aligned_lines = []
    overflow = []
    for line_index, line in enumerate(lines):
        assignments = []
        for syllable_index, syllable in enumerate(line["syllables"]):
            if note_index >= len(notes):
                overflow.append({
                    "line": line_index + 1, "syllable": syllable["syllable"],
                    "word": syllable["word"], "language": syllable["language"],
                })
                continue
            note = notes[note_index]
            assignments.append({
                **syllable, "note_index": note_index, "beat": note["beat"],
                "midi_note": note["note"], "duration_beats": note["duration_beats"],
                "velocity": note["velocity"],
            })
            note_index += 1
        aligned_lines.append({
            "line": line_index + 1, "section": line["section"],
            "source_text": line["text"], "syllable_count": len(line["syllables"]),
            "assignments": assignments,
        })
    total = sum(len(line["syllables"]) for line in lines)
    assigned = total - len(overflow)
    return {
        "schema_version": 1,
        "engine": "deterministic_syllable_note_mapping_v1",
        "time_signature": arrangement.get("time_signature", "4/4"),
        "alignment_method": "one estimated syllable per melody note, sequential by lyric line",
        "lines": aligned_lines,
        "summary": {
            "lyric_lines": len(lines), "estimated_syllables": total,
            "assigned_syllables": assigned, "unassigned_syllables": len(overflow),
            "available_melody_notes": len(notes), "unused_melody_notes": len(notes) - note_index,
            "coverage": round(assigned / total, 4) if total else 0.0,
            "status": "aligned" if not overflow else "insufficient_melody_notes",
        },
        "unassigned": overflow,
        "limitations": [
            "Syllable segmentation is heuristic for Latin-script English/Hinglish and Devanagari Hindi.",
            "One syllable per note is a planning convention; it does not model melisma or natural speech stress.",
            "No phonemes, pronunciation, singer range, vocal performance, or audio are generated or verified.",
            "The source MIDI melody is not modified by this alignment report.",
            "Human prosody review and a real singing renderer are still required.",
        ],
    }


def save_lyric_alignment(lyrics, arrangement_path, output_path, languages=("en",)):
    arrangement = json.loads(Path(arrangement_path).read_text(encoding="utf-8"))
    report = align_lyrics_to_melody(lyrics, arrangement, tuple(languages))
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report["output_file"] = str(target)
    return report
