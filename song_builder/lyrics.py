"""Language-aware lyric tokenization for Hindi, English, and code-switched songs.

Explicit inline markers use {hi}, {en}, or {hi-Latn}. Devanagari script is
recognized automatically; Latin-script Hindi needs an explicit {hi-Latn} marker.
"""
import re
import unicodedata
from collections import Counter

LANGUAGE_MARKER = re.compile(r"^\{([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\}$")
SECTION_HEADER = re.compile(r"^\[[^\]]+\]$")
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
WORD_SPLIT = re.compile(r"\s+")


def _default_language(languages):
    normalized = [tag.lower() for tag in languages]
    if len(normalized) == 1 and normalized[0] == "hi":
        return "hi"
    if len(normalized) == 1 and normalized[0] == "hi-latn":
        return "hi-Latn"
    return "en"


def _script_of(text):
    if DEVANAGARI.search(text):
        return "Devanagari"
    if any(unicodedata.category(char).startswith("L") for char in text):
        return "Latin" if text.isascii() else "Other"
    return "Common"


def parse_lyric_entries(lyrics, alignment="word", languages=("en",)):
    """Return clean score entries plus explicit/inferred language and script metadata.

    A marker changes the language for following entries:
      {hi}दिल से {en}I will rise {hi-Latn}mera sapna

    Markers are metadata only and are never sent to a voicebank as sung text.
    """
    if alignment not in {"word", "note"}:
        raise ValueError("alignment must be 'word' or 'note'")
    if alignment == "note" and "|" not in re.sub(r"(?m)^\s*\[[^\]]+\]\s*$", " ", lyrics or ""):
        raise ValueError("lyric_alignment='note' requires '|' separators between note entries.")
    source = re.sub(r"(?m)^\s*\[[^\]]+\]\s*$", " ", lyrics or "")
    raw_entries = source.split("|") if alignment == "note" else WORD_SPLIT.split(source.strip())
    active_language = _default_language(languages)
    entries = []
    for raw in raw_entries:
        value = raw.strip()
        if not value:
            if alignment == "note" and source.strip():
                raise ValueError("note-aligned lyrics contain an empty entry; remove repeated or trailing '|' separators.")
            continue
        parts = value.split() if alignment == "note" else [value]
        clean_parts = []
        for part in parts:
            marker = LANGUAGE_MARKER.fullmatch(part)
            if marker:
                active_language = marker.group(1)
                continue
            prefixed = re.match(r"^\{([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\}(.+)$", part)
            if prefixed:
                active_language = prefixed.group(1)
                part = prefixed.group(2)
            if part:
                clean_parts.append(part)
        if not clean_parts:
            continue
        clean_text = " ".join(clean_parts)
        inferred = "hi" if DEVANAGARI.search(clean_text) else active_language
        entries.append({
            "text": clean_text,
            "language": inferred,
            "script": _script_of(clean_text),
            "explicit_language": inferred == active_language,
        })
    counts = dict(Counter(entry["language"] for entry in entries))
    return {"entries": entries, "language_counts": counts, "entry_count": len(entries)}
