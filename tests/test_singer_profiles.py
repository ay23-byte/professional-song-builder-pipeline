import json

import pytest

from song_builder.singer_profiles import (
    inspect_singer_profiles,
    load_singer_registry,
    resolve_singer_profile,
)


def _registry(tmp_path):
    bank_hi = tmp_path / "HindiSinger"
    bank_en = tmp_path / "EnglishSinger"
    bank_hi.mkdir()
    bank_en.mkdir()
    return {
        "schema_version": 1,
        "profiles": [{
            "id": "test-multilingual",
            "name": "Test multilingual setup",
            "engine": "openutau-diffsinger",
            "tracks": [
                {"language": "hi", "singer_id": "HI_SINGER", "phonemizer": "HindiPhonemizer", "voicebank_path": str(bank_hi)},
                {"language": "en", "singer_id": "EN_SINGER", "phonemizer": "EnglishPhonemizer", "voicebank_path": str(bank_en)},
                {"language": "hi-Latn", "singer_id": "HINGLISH_SINGER", "phonemizer": "HinglishPhonemizer", "voicebank_path": str(bank_hi)},
            ],
            "license_name": "Test-only license placeholder",
            "license_url": "",
            "notes": "Unit-test profile only; no real singer is bundled.",
        }],
    }


def test_load_registry_and_resolve_exact_language_mapping(tmp_path):
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(_registry(tmp_path)), encoding="utf-8")
    selected = resolve_singer_profile(path, "test-multilingual", ("hi", "en", "hi-Latn"))
    assert selected["language_singers"] == {
        "hi": "HI_SINGER", "en": "EN_SINGER", "hi-Latn": "HINGLISH_SINGER",
    }
    assert selected["language_phonemizers"]["hi-Latn"] == "HinglishPhonemizer"
    assert selected["rendering_verified"] is False


def test_resolve_rejects_missing_requested_language(tmp_path):
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(_registry(tmp_path)), encoding="utf-8")
    with pytest.raises(ValueError, match="no exact language track"):
        resolve_singer_profile(path, "test-multilingual", ("hi", "ja"))


def test_resolve_checks_voicebank_paths_when_requested(tmp_path):
    data = _registry(tmp_path)
    data["profiles"][0]["tracks"][0]["voicebank_path"] = str(tmp_path / "missing")
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="voicebank path does not exist"):
        resolve_singer_profile(path, "test-multilingual", ("hi",), check_voicebank_paths=True)


def test_inspect_registry_reports_language_coverage(tmp_path):
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(_registry(tmp_path)), encoding="utf-8")
    report = inspect_singer_profiles(path, ("hi", "en", "hi-Latn"))
    assert report["profile_count"] == 1
    assert report["profiles"][0]["missing_requested_languages"] == []


def test_reject_duplicate_profile_ids_and_duplicate_language_tracks(tmp_path):
    data = _registry(tmp_path)
    data["profiles"].append(dict(data["profiles"][0]))
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate singer profile id"):
        load_singer_registry(path)


def test_unknown_profile_has_actionable_error(tmp_path):
    path = tmp_path / "singers.json"
    path.write_text(json.dumps(_registry(tmp_path)), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown singer profile"):
        inspect_singer_profiles(path, ("en",), "missing-profile")
