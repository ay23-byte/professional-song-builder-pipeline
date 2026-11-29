import json

import pytest

from song_builder.brief import SongBrief
from song_builder.music_research import (
    _parse_analysis,
    analyze_music_trends,
    fetch_chart,
)


@pytest.fixture
def brief():
    return SongBrief.from_dict({
        "title": "Nayi Subah", "theme": "hope after heartbreak",
        "genre": "indian-fusion", "mood": "hopeful", "song_type": "vocal",
        "lyrics_mode": "generate", "languages": ["hi", "en", "hi-Latn"],
        "code_switching": True, "duration_seconds": 180,
    })


def _analysis():
    return {
        "trend_summary": "A varied current chart snapshot.",
        "common_patterns": ["Multiple genres are represented."],
        "lyric_storytelling_patterns": ["Insufficient lyric evidence from metadata alone."],
        "arrangement_patterns": ["No audio was analyzed; avoid asserting arrangement facts."],
        "recommended_direction": ["Build an original emotional arc."],
        "originality_guardrails": ["Do not reuse reference hooks or lyrics."],
        "confidence_limitations": ["Chart metadata is not audio or lyric evidence."],
    }


def test_parse_analysis_requires_complete_schema():
    assert _parse_analysis(json.dumps(_analysis()))["trend_summary"]
    with pytest.raises(ValueError):
        _parse_analysis("{}")


def test_fetch_chart_parses_metadata(monkeypatch):
    payload = {"feed": {"results": [
        {"name": "Track A", "artistName": "Artist A", "releaseDate": "2026-11-01",
         "genres": [{"name": "Pop"}], "url": "https://music.apple.com/example"}
    ]}}

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps(payload).encode()

    monkeypatch.setattr("song_builder.music_research.urllib.request.urlopen",
                        lambda *args, **kwargs: Response())
    tracks = fetch_chart("in", 10)
    assert tracks[0]["rank"] == 1
    assert tracks[0]["title"] == "Track A"
    assert tracks[0]["genres"] == ["Pop"]


def test_fetch_chart_rejects_bad_country_and_limit():
    with pytest.raises(ValueError):
        fetch_chart("xx")
    with pytest.raises(ValueError):
        fetch_chart("in", 101)


def test_analyze_saves_report_with_provider(brief, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "not-real-test-key")
    chart = [{"rank": 1, "title": "Track A", "artist": "Artist A",
              "release_date": "2026-11-01", "genres": ["Pop"],
              "album": "", "apple_music_url": "https://music.apple.com/a",
              "source": "Apple Music public RSS chart"}]
    monkeypatch.setattr("song_builder.music_research.fetch_chart", lambda *a: chart)
    monkeypatch.setattr("song_builder.music_research._request_analysis",
                        lambda *a: json.dumps(_analysis()))
    output = tmp_path / "music_research_report.json"
    result = analyze_music_trends(brief, output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert result["provider"] == "gemini"
    assert saved["tracks"][0]["artist"] == "Artist A"
    assert saved["analysis"]["trend_summary"] == _analysis()["trend_summary"]
    assert "not-real-test-key" not in output.read_text(encoding="utf-8")


def test_no_key_fails_without_local_model(brief, tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ValueError, match="Set GEMINI_API_KEY"):
        analyze_music_trends(brief, tmp_path / "report.json")



def test_analyze_falls_back_when_public_chart_times_out(brief, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "not-real-test-key")
    monkeypatch.setattr(
        "song_builder.music_research.fetch_chart",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("Apple Music chart returned HTTP 504")),
    )
    captured = {}
    def fake_analysis(provider, model, prompt, timeout):
        captured["prompt"] = prompt
        return json.dumps({
            **_analysis(),
            "trend_summary": "Current chart evidence unavailable; recommendations are brief-led.",
            "confidence_limitations": ["No current chart snapshot was available."],
        })
    monkeypatch.setattr("song_builder.music_research._request_analysis", fake_analysis)
    output = tmp_path / "fallback_report.json"
    result = analyze_music_trends(brief, output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert result["chart_status"] == "unavailable_fallback"
    assert saved["tracks"] == []
    assert saved["chart_error"] == "Apple Music chart returned HTTP 504"
    assert "Do not invent current trends" in captured["prompt"]
    assert saved["ready_for_songwriting"] is True


def test_default_gemini_model_is_current_supported_model():
    from song_builder.music_research import DEFAULT_MODELS

    assert DEFAULT_MODELS["gemini"] == "gemini-3.8-flash"


def test_auto_provider_falls_back_to_groq_after_gemini_503(brief, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setattr(
        "song_builder.music_research.fetch_chart",
        lambda *args, **kwargs: [],
    )
    calls = []

    def fake_analysis(provider, model, prompt, timeout):
        calls.append(provider)
        if provider == "gemini":
            raise RuntimeError("gemini analysis API returned HTTP 503: overloaded")
        return json.dumps(_analysis())

    monkeypatch.setattr("song_builder.music_research._request_analysis", fake_analysis)
    result = analyze_music_trends(brief, tmp_path / "fallback.json", provider="auto")
    assert calls == ["gemini", "groq"]
    assert result["provider"] == "groq"
    assert result["model"] == "openai/gpt-oss-20b"



def test_auto_provider_recovers_primary_after_secondary_403(brief, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setattr("song_builder.music_research.fetch_chart", lambda *args, **kwargs: [])
    calls = []

    def fake_analysis(provider, model, prompt, timeout):
        calls.append(provider)
        if len(calls) == 1:
            raise RuntimeError("gemini analysis API returned HTTP 503: overloaded")
        if len(calls) == 2:
            raise RuntimeError("groq analysis API returned HTTP 403: error code: 1010")
        return json.dumps(_analysis())

    monkeypatch.setattr("song_builder.music_research._request_analysis", fake_analysis)
    result = analyze_music_trends(brief, tmp_path / "recovered.json", provider="auto")
    assert calls == ["gemini", "groq", "gemini"]
    assert result["provider"] == "gemini"
    assert result["model"] == "gemini-3.8-flash"


def test_analyze_default_model_none_uses_real_model_url_and_user_agent(
    brief, tmp_path, monkeypatch
):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr("song_builder.music_research.fetch_chart", lambda *args, **kwargs: [])
    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({
                "candidates": [{"content": {"parts": [{"text": json.dumps(_analysis())}]}}]
            }).encode("utf-8")

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = {k.lower(): v for k, v in request.header_items()}
        return Response()

    monkeypatch.setattr("song_builder.api_resilience.urllib.request.urlopen", fake_urlopen)
    result = analyze_music_trends(brief, tmp_path / "default_model.json", provider="auto", model=None)
    assert "/models/None:" not in captured["url"]
    assert "/models/gemini-3.8-flash:generateContent" in captured["url"]
    assert captured["headers"]["user-agent"] == "SongBuilder/0.1"
    assert result["model"] == "gemini-3.8-flash"

