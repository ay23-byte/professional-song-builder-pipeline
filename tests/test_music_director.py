import json

import pytest

from song_builder.music_director import direct_music_style, validate_direction


def _direction():
    return {
        "genre": "indian-fusion", "mood": "hopeful", "bpm": 112, "key": "D",
        "time_signature": "4/4",
        "arrangement_concept": ["intimate acoustic opening", "wide melodic chorus", "restrained bridge"],
        "creative_rationale": "A hopeful arc with an Indian-fusion palette suits the story.",
    }


def _brief():
    return {
        "title": "Nayi Subah", "theme": "hope after heartbreak",
        "genre": "pop", "mood": "emotional", "song_type": "vocal",
        "lyrics_mode": "generate", "languages": ["hi", "en", "hi-Latn"],
        "code_switching": True, "duration_seconds": 210, "bpm": 100,
        "key": "C", "time_signature": "4/4",
    }


def _research():
    return {
        "schema_version": 1, "generated_at_utc": "2026-11-29T10:00:00+00:00",
        "source": "Apple Music public RSS chart", "country": "in",
        "tracks": [{"rank": 1, "title": "Do not leak this title", "artist": "Do not leak this artist"}],
        "analysis": {
            "trend_summary": "A varied chart snapshot with metadata only.",
            "common_patterns": ["Several broad pop genre labels appear."],
            "lyric_storytelling_patterns": ["Insufficient lyric evidence."],
            "arrangement_patterns": ["A large chorus is only a broad hypothesis."],
            "recommended_direction": ["Tell an original story of rebuilding confidence."],
            "originality_guardrails": ["Do not imitate any reference song or artist."],
            "confidence_limitations": ["No audio or lyrics were analyzed."],
        },
        "evidence_boundary": "Metadata only; no audio or lyrics.",
    }


@pytest.mark.parametrize("field,value", [
    ("genre", "unknown"), ("mood", "unknown"), ("bpm", 201),
    ("key", "H"), ("time_signature", "5/4"),
])
def test_rejects_invalid_direction_values(field, value):
    payload = _direction()
    payload[field] = value
    with pytest.raises(ValueError):
        validate_direction(payload)


def test_rejects_extra_or_missing_keys():
    payload = _direction()
    payload["artist_to_copy"] = "someone"
    with pytest.raises(ValueError, match="exactly"):
        validate_direction(payload)


def test_director_saves_direction_and_preserves_immutable_brief_fields(monkeypatch, tmp_path):
    from song_builder import music_director

    brief_path = tmp_path / "brief.json"
    report_path = tmp_path / "research.json"
    out = tmp_path / "out"
    brief_path.write_text(json.dumps(_brief()), encoding="utf-8")
    report_path.write_text(json.dumps(_research()), encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    captured = {}

    def fake_call(provider, model, prompt, timeout):
        captured.update(provider=provider, model=model, prompt=prompt, timeout=timeout)
        return json.dumps(_direction())

    monkeypatch.setattr(music_director, "_call_provider", fake_call)
    result = direct_music_style(brief_path, report_path, out, timeout=25)
    directed = json.loads((out / "directed_brief.json").read_text(encoding="utf-8"))
    saved = json.loads((out / "song_direction.json").read_text(encoding="utf-8"))
    assert result["provider"] == "gemini"
    assert directed["genre"] == "indian-fusion"
    assert directed["mood"] == "hopeful"
    assert directed["bpm"] == 112
    assert directed["key"] == "D"
    assert directed["title"] == _brief()["title"]
    assert directed["theme"] == _brief()["theme"]
    assert directed["languages"] == _brief()["languages"]
    assert directed["duration_seconds"] == _brief()["duration_seconds"]
    assert directed["song_type"] == "vocal"
    assert saved["research_provenance"]["chart_entries_analyzed"] == 1
    assert "Do not leak this title" not in captured["prompt"]
    assert "Do not leak this artist" not in captured["prompt"]
    assert "test-gemini-key" not in json.dumps(saved)


def test_auto_provider_uses_groq_if_gemini_missing(monkeypatch, tmp_path):
    from song_builder import music_director

    brief_path = tmp_path / "brief.json"
    report_path = tmp_path / "research.json"
    brief_path.write_text(json.dumps(_brief()), encoding="utf-8")
    report_path.write_text(json.dumps(_research()), encoding="utf-8")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(music_director, "_call_provider", lambda *args: json.dumps(_direction()))
    result = direct_music_style(brief_path, report_path, tmp_path / "out")
    assert result["provider"] == "groq"


def test_rejects_invalid_research_before_call(monkeypatch, tmp_path):
    from song_builder import music_director

    brief_path = tmp_path / "brief.json"
    report_path = tmp_path / "bad.json"
    brief_path.write_text(json.dumps(_brief()), encoding="utf-8")
    report_path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(
        music_director, "_call_provider",
        lambda *args: pytest.fail("provider must not be called for invalid research"),
    )
    with pytest.raises(ValueError, match="schema_version 1"):
        direct_music_style(brief_path, report_path, tmp_path / "out")


def test_director_default_model_none_uses_real_model_url_and_accepts_chart_fallback(
    monkeypatch, tmp_path
):
    brief_path = tmp_path / "brief.json"
    report_path = tmp_path / "research.json"
    fallback_research = {
        **_research(),
        "source": None,
        "chart_status": "unavailable_fallback",
        "tracks": [],
    }
    brief_path.write_text(json.dumps(_brief()), encoding="utf-8")
    report_path.write_text(json.dumps(fallback_research), encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({
                "candidates": [{"content": {"parts": [{"text": json.dumps(_direction())}]}}]
            }).encode("utf-8")

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = {k.lower(): v for k, v in request.header_items()}
        return Response()

    monkeypatch.setattr("song_builder.api_resilience.urllib.request.urlopen", fake_urlopen)
    result = direct_music_style(brief_path, report_path, tmp_path / "out", provider="auto", model=None)
    assert "/models/None:" not in captured["url"]
    assert "/models/gemini-3.8-flash:generateContent" in captured["url"]
    assert captured["headers"]["user-agent"] == "SongBuilder/0.1"
    assert result["model"] == "gemini-3.8-flash"

