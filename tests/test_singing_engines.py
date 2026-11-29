from song_builder.brief import SongBrief
from song_builder.hardware import detect_host_profile
from song_builder.singing_engines import singing_engine_report


def test_host_profile_is_best_effort_and_has_no_readiness_claim():
    host = detect_host_profile()
    assert host["detection"] == "best-effort"
    assert host["operating_system"]
    assert host["python_version"]
    assert "accelerators" in host
    assert host["accelerators"]["intel_iris_xe_detected"] is None


def test_report_does_not_claim_an_engine_is_ready():
    report = singing_engine_report()
    assert report["automatic_singing_ready"] is False
    assert report["actual_audio_tested"] is False
    assert all(engine["automatic_pipeline_ready"] is False for engine in report["engines"])
    assert {engine["id"] for engine in report["engines"]} == {
        "openutau-diffsinger", "soulx-singer", "vocalrender", "yue2",
        "tcsinger2", "yingmusic-singer-plus", "techsinger", "freesvc",
        "soulx-singer-svc"
    }


def test_hindi_hinglish_request_is_flagged_for_unverified_candidates():
    brief = SongBrief(title="Hinglish test", song_type="both", lyrics="Dil se let's go",
                      languages=("hi-Latn", "en"), code_switching=True)
    report = singing_engine_report(brief)
    assert report["requested_languages"] == ["en", "hi"]
    by_id = {engine["id"]: engine for engine in report["engines"]}
    assert by_id["openutau-diffsinger"]["requested_language_fit"] == "unverified-for-Hindi-Hinglish"
    assert by_id["soulx-singer"]["requested_language_fit"] == "unsupported-Hindi-Hinglish"
    assert by_id["vocalrender"]["requested_language_fit"] == "unsupported-Hindi-Hinglish"
    assert by_id["yue2"]["requested_language_fit"] == "unverified-for-requested-languages"


def test_english_request_does_not_claim_soulx_or_vocalrender_are_integrated():
    brief = SongBrief(title="English test", song_type="vocal", lyrics="Hello")
    report = singing_engine_report(brief)
    soulx = next(item for item in report["engines"] if item["id"] == "soulx-singer")
    vocalrender = next(item for item in report["engines"] if item["id"] == "vocalrender")
    assert soulx["requested_language_fit"] == "published-language-coverage"
    assert soulx["automatic_pipeline_ready"] is False
    assert vocalrender["requested_language_fit"] == "not-verified-for-requested-language"


def test_injected_host_profile_drives_fit_without_detecting_real_hardware():
    host = {"operating_system": "Windows", "python_version": "3.12.1",
            "accelerators": {"cuda_available": False}}
    report = singing_engine_report(host_profile=host)
    assert report["hardware_profile"] == host
    yue2 = next(item for item in report["engines"] if item["id"] == "yue2")
    assert yue2["python_fit"] == "python-version-compatible-only"
    assert yue2["host_fit"] == "not-a-fit-without-cuda"


def test_singing_voice_conversion_is_not_misclassified_as_synthesis():
    report = singing_engine_report()
    by_id = {engine["id"]: engine for engine in report["engines"]}
    for engine_id in ("freesvc", "soulx-singer-svc"):
        engine = by_id[engine_id]
        assert "voice conversion" in engine["role"]
        assert engine["automatic_pipeline_ready"] is False
        assert any("already-sung" in blocker or "source singing" in blocker
                   for blocker in engine["blockers"])


def test_english_melody_editing_candidate_requires_reference_and_does_not_claim_hindi():
    brief = SongBrief(title="Hindi and English", song_type="vocal",
                      lyrics="Dil se hello", languages=("hi", "en"))
    report = singing_engine_report(brief)
    ying = next(item for item in report["engines"]
                if item["id"] == "yingmusic-singer-plus")
    assert ying["requested_language_fit"] == "unsupported-Hindi-Hinglish"
    assert any("existing clean vocal melody reference" in blocker
               for blocker in ying["blockers"])


def test_hindi_speech_tts_is_explicitly_excluded_from_singing_engines():
    report = singing_engine_report()
    excluded = {item["id"]: item for item in report["excluded_speech_generators"]}
    assert "voxcpm2" in excluded
    assert "not a score-conditioned singing synthesizer" in excluded["voxcpm2"]["reason"]
