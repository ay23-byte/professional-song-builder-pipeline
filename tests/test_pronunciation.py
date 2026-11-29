import json

import pytest

from song_builder.brief import SongBrief
from song_builder.pronunciation import (
    inspect_pronunciation_coverage,
    load_pronunciation_lexicon,
)


def _brief():
    return SongBrief(
        title="Lexicon coverage",
        song_type="vocal",
        languages=("hi", "en", "hi-Latn"),
        lyric_alignment="note",
        lyrics="{hi}दिल | {en}will | {hi-Latn}mera | + | {hi}से",
        duration_seconds=60,
    )


def test_exact_language_scoped_pronunciation_coverage(tmp_path):
    lexicon = {
        "version": 1,
        "languages": {
            "hi": {"दिल": ["DIL_ALIAS"], "से": ["SE_ALIAS"]},
            "en": {"will": ["W", "IH", "L"]},
            "hi-Latn": {"mera": ["ME", "RA"]},
        },
    }
    path = tmp_path / "lexicon.json"
    path.write_text(json.dumps(lexicon, ensure_ascii=False), encoding="utf-8")

    report = inspect_pronunciation_coverage(_brief(), path)

    assert report["status"] == "complete"
    assert report["entries_checked"] == 4
    assert report["matched_count"] == 4
    assert report["missing_count"] == 0
    assert len(report["skipped_sustain_entries"]) == 1
    assert report["matched"][2]["phonemes"] == ["ME", "RA"]


def test_missing_word_is_reported_without_guessing(tmp_path):
    path = tmp_path / "lexicon.json"
    path.write_text(json.dumps({
        "version": 1,
        "languages": {"hi": {"दिल": ["DIL_ALIAS"]}},
    }, ensure_ascii=False), encoding="utf-8")

    report = inspect_pronunciation_coverage(_brief(), path)

    assert report["status"] == "incomplete"
    assert report["missing"] == [
        {"entry_index": 1, "language": "en", "text": "will"},
        {"entry_index": 2, "language": "hi-Latn", "text": "mera"},
        {"entry_index": 4, "language": "hi", "text": "से"},
    ]


@pytest.mark.parametrize("payload", [
    {},
    {"version": 2, "languages": {"hi": {}}},
    {"version": 1, "languages": {"hi": {"दिल": []}}},
    {"version": 1, "languages": {"hi": {"दिल": [""]}}},
])
def test_invalid_lexicon_is_rejected(tmp_path, payload):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        load_pronunciation_lexicon(path)
