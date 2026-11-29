from song_builder.brief import SongBrief
from song_builder.singing_engines import singing_engine_report


def test_report_does_not_claim_an_engine_is_ready():
    report = singing_engine_report()
    assert report["automatic_singing_ready"] is False
    assert report["actual_audio_tested"] is False
    assert all(engine["automatic_pipeline_ready"] is False for engine in report["engines"])


def test_hindi_hinglish_request_is_flagged_for_all_unverified_candidates():
    brief = SongBrief(
        title="Hinglish test",
        song_type="both",
        lyrics="Dil se let's go",
        languages=("hi-Latn", "en"),
        code_switching=True,
    )
    report = singing_engine_report(brief)
    assert report["requested_languages"] == ["en", "hi"]
    openutau, soulx, vocalrender = report["engines"]
    assert openutau["requested_language_fit"] == "unverified-for-Hindi-Hinglish"
    assert soulx["requested_language_fit"] == "unsupported-Hindi-Hinglish"
    assert vocalrender["requested_language_fit"] == "unsupported-Hindi-Hinglish"


def test_english_request_does_not_claim_soulx_or_vocalrender_are_integrated():
    brief = SongBrief(title="English test", song_type="vocal", lyrics="Hello")
    report = singing_engine_report(brief)
    soulx = next(item for item in report["engines"] if item["id"] == "soulx-singer")
    vocalrender = next(item for item in report["engines"] if item["id"] == "vocalrender")
    assert soulx["requested_language_fit"] == "published-language-coverage"
    assert soulx["automatic_pipeline_ready"] is False
    assert vocalrender["requested_language_fit"] == "not-verified-for-requested-language"
