import json

from song_builder.brief import SongBrief
from song_builder.openutau_bundle import prepare_openutau_bundle


def test_creates_complete_multilingual_openutau_handoff(tmp_path):
    brief = SongBrief(
        title="Dil Se Rise",
        genre="indian-fusion",
        mood="hopeful",
        language="multilingual",
        languages=("hi", "en", "hi-Latn"),
        code_switching=True,
        bpm=96,
        duration_seconds=60,
        song_type="vocal",
        lyric_alignment="note",
        lyrics=(
            "[Verse 1]\n{hi}दिल | {hi}से | {hi-Latn}mera | "
            "{en}will | {en}rise | +"
        ),
    )
    result = prepare_openutau_bundle(
        brief,
        tmp_path / "handoff",
        language_singers={"hi": "HindiBank", "en": "EnglishBank", "hi-Latn": "HinglishBank"},
        language_phonemizers={"hi": "HindiPhonemizer", "en": "EnglishPhonemizer",
                              "hi-Latn": "HinglishPhonemizer"},
    )
    bundle = tmp_path / "handoff"
    assert result["rendering_status"] == "prepared_not_rendered"
    assert result["track_count"] == 3
    assert result["languages"] == ["hi", "en", "hi-Latn"]
    assert set(result["files"]) == {
        "song.ustx", "arrangement.mid", "arrangement.json", "lyrics.txt",
        "render-manifest.json", "RENDER_CHECKLIST.md",
    }
    manifest = json.loads((bundle / "render-manifest.json").read_text(encoding="utf-8"))
    assert manifest["rendering_status"] == "prepared_not_rendered"
    assert manifest["tracks"][0]["singer_id"] == "HindiBank"
    assert manifest["render_output_requirements"]["sample_rate_hz"] == 44100
    assert "not an automatic render" in (bundle / "RENDER_CHECKLIST.md").read_text(encoding="utf-8")


def test_optional_pronunciation_lexicon_coverage_is_reported(tmp_path):
    brief = SongBrief(title="English", song_type="vocal", lyrics="hello world")
    lexicon = tmp_path / "lexicon.json"
    lexicon.write_text(json.dumps({
        "version": 1,
        "languages": {"en": {"hello": ["HH", "AH", "L", "OW"]}},
    }), encoding="utf-8")
    result = prepare_openutau_bundle(
        brief, tmp_path / "bundle", singer_id="Singer", phonemizer="English",
        lexicon_path=lexicon,
    )
    assert result["pronunciation_coverage"] == "incomplete"
    manifest = json.loads((tmp_path / "bundle" / "render-manifest.json").read_text())
    assert manifest["pronunciation_lexicon_check"]["missing_count"] == 1


def test_multilingual_bundle_requires_complete_voice_mapping(tmp_path):
    brief = SongBrief(title="Mixed", song_type="vocal", languages=("hi", "en"),
                      code_switching=True, lyrics="{hi}नमस्ते {en}hello")
    try:
        prepare_openutau_bundle(brief, tmp_path / "bundle",
                                language_singers={"hi": "H"}, language_phonemizers={"hi": "P"})
    except ValueError as error:
        assert "singer IDs" in str(error) and "phonemizers" in str(error)
    else:
        raise AssertionError("missing language renderers should be rejected")
