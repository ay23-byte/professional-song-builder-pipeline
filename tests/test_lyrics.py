from song_builder.lyrics import parse_lyric_entries


def test_devanagari_is_detected_as_hindi():
    result = parse_lyric_entries("दिल से मेरा", languages=("hi",))
    assert [entry["language"] for entry in result["entries"]] == ["hi", "hi", "hi"]
    assert result["language_counts"] == {"hi": 3}
    assert all(entry["script"] == "Devanagari" for entry in result["entries"])


def test_hinglish_inline_markers_switch_languages_and_are_removed():
    result = parse_lyric_entries(
        "{hi}दिल से {en}I will rise {hi-Latn}mera sapna",
        languages=("hi", "en", "hi-Latn"),
    )
    assert [entry["text"] for entry in result["entries"]] == [
        "दिल", "से", "I", "will", "rise", "mera", "sapna"
    ]
    assert [entry["language"] for entry in result["entries"]] == [
        "hi", "hi", "en", "en", "en", "hi-Latn", "hi-Latn"
    ]
    assert result["language_counts"] == {"hi": 2, "en": 3, "hi-Latn": 2}


def test_latin_hinglish_requires_explicit_marker():
    result = parse_lyric_entries("{hi-Latn}mera dil dhadke", languages=("hi-Latn",))
    assert all(entry["language"] == "hi-Latn" for entry in result["entries"])


def test_note_alignment_preserves_entry_boundaries_and_language():
    result = parse_lyric_entries(
        "{hi}दिल | {en}my | {hi-Latn}sapna | +",
        alignment="note",
        languages=("hi", "en", "hi-Latn"),
    )
    assert [entry["text"] for entry in result["entries"]] == ["दिल", "my", "sapna", "+"]
    assert [entry["language"] for entry in result["entries"]] == [
        "hi", "en", "hi-Latn", "hi-Latn"
    ]
