import pytest

from song_builder.prosody import analyze_prosody


def test_prosody_reports_possible_english_stress_on_offbeat():
    report = analyze_prosody({
        "lines": [{
            "line": 1, "section": "Verse",
            "assignments": [{
                "word": "together", "syllable": "to", "syllable_index": 0,
                "language": "en", "is_stressed": True, "beat": 0.25, "duration_beats": 0.75,
                "midi_note": 64,
            }],
        }],
    })
    assert report["summary"]["syllables_analyzed"] == 1
    assert report["summary"]["possible_stress_placement_warnings"] == 1
    assert report["warnings"][0]["reason"] == "possible_stressed_syllable_on_weak_position"


def test_prosody_does_not_guess_stress_from_first_syllable():
    report = analyze_prosody({
        "lines": [{
            "line": 1, "section": "Chorus",
            "assignments": [{
                "word": "together", "syllable": "to", "syllable_index": 0,
                "language": "en", "beat": 0.5, "duration_beats": 0.8,
                "midi_note": 60,
            }],
        }],
    })
    assert report["lines"][0]["assignments"][0]["stress_hint"] == "unknown"
    assert report["summary"]["possible_stress_placement_warnings"] == 0


def test_prosody_flags_short_phrase_ending_without_modifying_alignment():
    source = {
        "lines": [{
            "line": 1, "section": "Verse",
            "assignments": [{
                "word": "rise", "syllable": "rise", "syllable_index": 0,
                "language": "en", "beat": 0.0, "duration_beats": 0.25,
                "midi_note": 72,
            }],
        }],
    }
    report = analyze_prosody(source)
    assert report["summary"]["phrase_ending_warnings"] == 1
    assert source["lines"][0]["assignments"][0]["duration_beats"] == 0.25


def test_prosody_rejects_invalid_alignment():
    with pytest.raises(TypeError, match="lines list"):
        analyze_prosody({})
