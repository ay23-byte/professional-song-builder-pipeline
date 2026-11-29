"""Exact, user-authored pronunciation lexicon validation.

The lexicon is a review aid, not an automatic phonemizer. Phoneme strings are
kept as user-provided aliases and are not injected into USTX until a specific
voicebank's override schema has been verified.
"""
import json
import unicodedata
from pathlib import Path

from .lyrics import parse_lyric_entries


def _normalize_word(value):
    return unicodedata.normalize("NFC", value).casefold()


def load_pronunciation_lexicon(path):
    """Load a versioned JSON lexicon mapping language tags and words to aliases."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("pronunciation lexicon must be a JSON object with version: 1")
    languages = data.get("languages")
    if not isinstance(languages, dict) or not languages:
        raise ValueError("pronunciation lexicon requires a non-empty 'languages' object")
    normalized = {}
    for language, words in languages.items():
        if not isinstance(language, str) or not language.strip():
            raise ValueError("lexicon language keys must be non-empty language tags")
        if not isinstance(words, dict):
            raise ValueError(f"lexicon language {language!r} must map words to phoneme lists")
        normalized[language] = {}
        for word, phonemes in words.items():
            if not isinstance(word, str) or not word.strip():
                raise ValueError(f"lexicon words for {language!r} must be non-empty strings")
            if (not isinstance(phonemes, list) or not phonemes
                    or any(not isinstance(item, str) or not item.strip() for item in phonemes)):
                raise ValueError(
                    f"phonemes for {language}:{word} must be a non-empty list of non-empty strings"
                )
            key = _normalize_word(word.strip())
            if key in normalized[language]:
                raise ValueError(f"duplicate normalized lexicon word for {language}:{word}")
            normalized[language][key] = list(phonemes)
    return normalized


def inspect_pronunciation_coverage(brief, lexicon_path):
    """Report exact lexicon coverage without guessing phonemes or syllable boundaries."""
    brief.validate()
    parsed = parse_lyric_entries(
        brief.lyrics, brief.lyric_alignment, brief.effective_languages
    )
    lexicon = load_pronunciation_lexicon(lexicon_path)
    matched = []
    missing = []
    skipped = []
    for index, entry in enumerate(parsed["entries"]):
        word = entry["text"].strip()
        if word == "+":
            skipped.append({"entry_index": index, "language": entry["language"], "text": word})
            continue
        phonemes = lexicon.get(entry["language"], {}).get(_normalize_word(word))
        item = {
            "entry_index": index,
            "language": entry["language"],
            "text": word,
        }
        if phonemes is None:
            missing.append(item)
        else:
            matched.append({**item, "phonemes": phonemes})
    total = len(matched) + len(missing)
    return {
        "lexicon_path": str(lexicon_path),
        "entries_checked": total,
        "matched_count": len(matched),
        "missing_count": len(missing),
        "coverage_ratio": (len(matched) / total) if total else 1.0,
        "matched": matched,
        "missing": missing,
        "skipped_sustain_entries": skipped,
        "status": "complete" if not missing else "incomplete",
        "limitations": [
            "Exact word lookup only; no automatic transliteration, syllabification, or phoneme generation.",
            "Phoneme strings are user-authored voicebank aliases and must be checked against the installed bank.",
            "This report does not modify USTX notes or guarantee that OpenUtau will accept these aliases.",
            "A rendered WAV must still be auditioned for pronunciation, timing, and singing quality.",
        ],
    }
