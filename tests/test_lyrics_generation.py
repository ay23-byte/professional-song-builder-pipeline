import json

import pytest

from song_builder.brief import SongBrief
from song_builder.lyrics_generation import (
    generate_lyrics,
    validate_generated_lyrics,
)


def _brief(**kwargs):
    values = {
        "title": "Dil Se Door",
        "theme": "Two people separated by distance but emotionally connected",
        "song_type": "vocal",
        "lyrics_mode": "generate",
        "languages": ("hi", "en", "hi-Latn"),
        "code_switching": True,
    }
    values.update(kwargs)
    return SongBrief(**values)


def _payload():
    return {
        "title": "Dil Se Door",
        "language_plan": ["hi", "en", "hi-Latn"],
        "sections": [
            {"name": "Verse 1", "lyrics": "{hi}दूरियों में भी तेरा एहसास"},
            {"name": "Chorus", "lyrics": "{hi}दिल से दूर नहीं {en}you are with me"},
            {"name": "Verse 2", "lyrics": "{hi-Latn}raat bhar teri yaad chale"},
            {"name": "Chorus", "lyrics": "{hi}दिल से दूर नहीं {en}you are with me"},
            {"name": "Bridge", "lyrics": "{hi-Latn}faasle kam ho jaayenge"},
            {"name": "Final Chorus", "lyrics": "{hi}दिल से दूर नहीं {en}you are with me"},
        ],
    }


def test_validate_multilingual_generated_lyrics():
    result = validate_generated_lyrics(_payload(), _brief())
    assert result["validation"] == "structure_and_language_validated"
    assert result["language_plan"] == ["en", "hi", "hi-Latn"]
    assert "[Verse 1]" in result["lyrics"]
    assert result["singing_or_pronunciation_verified"] is False


def test_rejects_missing_verse_or_chorus():
    payload = _payload()
    payload["sections"] = [
        {"name": "Verse 2", "lyrics": "one line"},
        {"name": "Chorus", "lyrics": "a hook"},
        {"name": "Bridge", "lyrics": "a change"},
        {"name": "Final Chorus", "lyrics": "the hook"},
    ]
    with pytest.raises(ValueError, match="Verse 1"):
        validate_generated_lyrics(payload, _brief())


def test_rejects_unrequested_language():
    payload = _payload()
    payload["sections"][0]["lyrics"] = "{fr}bonjour mon amour"
    with pytest.raises(ValueError, match="unrequested language"):
        validate_generated_lyrics(payload, _brief())


def test_rejects_language_switch_when_disabled():
    brief = _brief(languages=("hi",), code_switching=False)
    payload = _payload()
    payload["sections"] = [
        {"name": "Verse 1", "lyrics": "{hi}दिल में तेरा नाम"},
        {"name": "Chorus", "lyrics": "{hi}तू ही मेरा"},
        {"name": "Verse 2", "lyrics": "{hi}रातों का पैगाम"},
        {"name": "Chorus", "lyrics": "{en}you are my light"},
    ]
    with pytest.raises(ValueError, match="switched languages"):
        validate_generated_lyrics(payload, brief)


def test_generate_lyrics_uses_local_endpoint_and_writes_report(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"message": {"content": json.dumps(_payload(), ensure_ascii=False)}}).encode()

    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode())
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(lyrics_generation.urllib.request, "urlopen", fake_urlopen)
    output = tmp_path / "lyrics.txt"
    result = generate_lyrics(_brief(), output, model="test-model")
    assert captured["url"] == "http://127.0.0.1:11434/api/chat"
    assert captured["body"]["model"] == "test-model"
    assert captured["body"]["stream"] is False
    assert result["provider"] == "local_ollama_compatible"
    assert output.exists()
    assert output.with_suffix(".txt.json").exists()


def test_instrumental_brief_cannot_generate_lyrics(tmp_path):
    with pytest.raises(ValueError, match="requires a vocal"):
        generate_lyrics(SongBrief(title="No lyrics", song_type="instrumental"), tmp_path / "x.txt")


@pytest.mark.parametrize("provider,key_name,response_body", [
    ("groq", "GROQ_API_KEY", {"choices": [{"message": {"content": json.dumps(_payload(), ensure_ascii=False)}}]}),
    ("gemini", "GEMINI_API_KEY", {"candidates": [{"content": {"parts": [{"text": json.dumps(_payload(), ensure_ascii=False)}]}}]}),
])
def test_cloud_provider_generates_validated_lyrics(provider, key_name, response_body, monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    monkeypatch.setenv(key_name, "test-api-key")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(response_body, ensure_ascii=False).encode()

    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data.decode())
        return FakeResponse()

    monkeypatch.setattr(lyrics_generation.urllib.request, "urlopen", fake_urlopen)
    output = tmp_path / f"{provider}.txt"
    result = generate_lyrics(_brief(), output, timeout=30, provider=provider)
    assert result["provider"] == provider
    assert result["validation"] == "structure_and_language_validated"
    assert result["singing_or_pronunciation_verified"] is False
    assert output.exists()
    assert output.with_suffix(".txt.json").exists()
    assert "test-api-key" not in json.dumps(result)
    assert captured["url"].startswith("https://")
    if provider == "groq":
        assert captured["body"]["model"] == "openai/gpt-oss-20b"
    else:
        assert "generateContent" in captured["url"]
        assert "/models/gemini-3.8-flash:" in captured["url"]
        assert result["model"] == "gemini-3.8-flash"


def test_auto_provider_prefers_gemini_when_both_keys_exist(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    captured = {}

    def fake_remote(brief, provider, model, timeout, research_context=None):
        captured["provider"] = provider
        return {"lyrics": "[Verse 1]\\nA complete lyric draft for this test with enough words",
                "provider": provider}

    monkeypatch.setattr(lyrics_generation, "_remote_lyrics", fake_remote)
    result = generate_lyrics(
        _brief(), tmp_path / "auto.txt", provider="auto",
    )
    assert captured["provider"] == "gemini"
    assert result["provider"] == "gemini"


def _research_report():
    return {
        "schema_version": 1,
        "generated_at_utc": "2026-11-29T10:00:00+00:00",
        "source": "Apple Music public RSS chart",
        "country": "in",
        "tracks": [
            {"rank": 1, "title": "Reference Track Name", "artist": "Reference Artist"}
        ],
        "analysis": {
            "trend_summary": "The snapshot is metadata only and suggests varied pop subgenres.",
            "common_patterns": ["Several chart entries carry pop genre labels."],
            "lyric_storytelling_patterns": ["Insufficient lyric evidence without listening notes."],
            "arrangement_patterns": ["A restrained verse-to-large-chorus arc is a hypothesis, not an observation."],
            "recommended_direction": ["Write a fresh story about choosing hope after a difficult separation."],
            "originality_guardrails": ["Do not reuse any reference hook, lyric, melody, or artist identity."],
            "confidence_limitations": ["Chart rank is a snapshot; no audio or lyrics were analyzed."],
        },
        "evidence_boundary": "Chart metadata only; no audio or copyrighted lyrics were fetched.",
    }


def test_load_research_context_uses_aggregate_findings_not_reference_track_names(tmp_path):
    from song_builder.lyrics_generation import _prompt_for, load_research_context

    path = tmp_path / "music_research_report.json"
    path.write_text(json.dumps(_research_report()), encoding="utf-8")
    context = load_research_context(path)
    prompt = _prompt_for(_brief(), context)
    assert "choosing hope after a difficult separation" in prompt
    assert "Reference Track Name" not in prompt
    assert "Reference Artist" not in prompt
    assert "metadata-only evidence" in prompt
    assert context["chart_entries_analyzed"] == 1


def test_load_research_context_rejects_invalid_schema(tmp_path):
    from song_builder.lyrics_generation import load_research_context

    path = tmp_path / "bad-report.json"
    path.write_text(json.dumps({"schema_version": 99}), encoding="utf-8")
    with pytest.raises(ValueError, match="schema_version 1"):
        load_research_context(path)


def test_load_research_context_accepts_unavailable_chart_fallback_only(tmp_path):
    from song_builder.lyrics_generation import load_research_context

    fallback = {
        **_research_report(),
        "source": None,
        "chart_status": "unavailable_fallback",
        "tracks": [],
    }
    fallback_path = tmp_path / "fallback.json"
    fallback_path.write_text(json.dumps(fallback), encoding="utf-8")
    context = load_research_context(fallback_path)
    assert context["chart_entries_analyzed"] == 0
    assert context["source"] == "unavailable_chart_fallback"

    empty_without_fallback = {**_research_report(), "tracks": []}
    bad_path = tmp_path / "empty-tracks.json"
    bad_path.write_text(json.dumps(empty_without_fallback), encoding="utf-8")
    with pytest.raises(ValueError, match="non-empty tracks"):
        load_research_context(bad_path)


def test_generate_lyrics_records_research_provenance(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    report = tmp_path / "music_research_report.json"
    report.write_text(json.dumps(_research_report()), encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    captured = {}

    def fake_remote(brief, provider, model, timeout, research_context=None):
        captured["context"] = research_context
        return {
            "lyrics": "[Verse 1]\\nA new beginning starts tonight",
            "provider": provider,
            "model": model or "test-model",
        }

    monkeypatch.setattr(lyrics_generation, "_remote_lyrics", fake_remote)
    output = tmp_path / "lyrics.txt"
    result = generate_lyrics(
        _brief(), output, provider="gemini", research_report=report,
    )
    assert captured["context"]["recommended_direction"] == [
        "Write a fresh story about choosing hope after a difficult separation."
    ]
    assert result["research_influence"]["used"] is True
    assert result["research_influence"]["chart_entries_analyzed"] == 1
    sidecar = json.loads(output.with_suffix(".txt.json").read_text(encoding="utf-8"))
    assert sidecar["research_influence"]["country"] == "in"


def test_generate_lyrics_rejects_bad_research_before_provider_call(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    report = tmp_path / "bad.json"
    report.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        lyrics_generation, "_remote_lyrics",
        lambda *args, **kwargs: pytest.fail("provider must not be called"),
    )
    with pytest.raises(ValueError, match="schema_version 1"):
        generate_lyrics(
            _brief(), tmp_path / "lyrics.txt", provider="gemini",
            research_report=report,
        )


def test_default_gemini_lyrics_model_is_current_supported_model():
    from song_builder.lyrics_generation import REMOTE_DEFAULT_MODELS

    assert REMOTE_DEFAULT_MODELS["gemini"] == "gemini-3.8-flash"



def test_groq_request_avoids_server_side_json_mode(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    monkeypatch.setenv("GROQ_API_KEY", "test-api-key")

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({
                "choices": [{"message": {"content": json.dumps(_payload(), ensure_ascii=False)}}]
            }).encode()

    captured = {}
    def fake_urlopen(request, timeout):
        captured["body"] = json.loads(request.data.decode())
        return FakeResponse()

    monkeypatch.setattr(lyrics_generation.urllib.request, "urlopen", fake_urlopen)
    result = generate_lyrics(_brief(), tmp_path / "groq.txt", provider="groq")
    assert "response_format" not in captured["body"]
    assert result["provider"] == "groq"
    assert result["validation"] == "structure_and_language_validated"


def test_auto_fallback_does_not_retry_primary_after_daily_quota_exhaustion(monkeypatch):
    from song_builder.api_resilience import call_with_auto_fallback

    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    calls = []

    def operation(provider):
        calls.append(provider)
        if provider == "gemini":
            raise RuntimeError(
                "Gemini API returned HTTP 429 RESOURCE_EXHAUSTED: free tier daily quota exceeded"
            )
        raise RuntimeError("Groq returned HTTP 400 json_validate_failed")

    with pytest.raises(RuntimeError, match="All configured AI providers failed"):
        call_with_auto_fallback("gemini", True, operation)
    assert calls == ["gemini", "groq"]



def test_groq_retries_empty_completion_once_with_repair_prompt(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    monkeypatch.setenv("GROQ_API_KEY", "test-api-key")
    responses = [
        {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]},
        {"choices": [{"message": {"content": json.dumps(_payload(), ensure_ascii=False)}, "finish_reason": "stop"}]},
    ]
    captured = []

    class FakeResponse:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(self.body, ensure_ascii=False).encode()

    def fake_urlopen(request, timeout):
        captured.append(json.loads(request.data.decode()))
        return FakeResponse(responses.pop(0))

    monkeypatch.setattr(lyrics_generation, "open_url_with_retry", lambda request, timeout, provider, operation: fake_urlopen(request, timeout))
    result = generate_lyrics(_brief(), tmp_path / "groq-retry.txt", provider="groq")

    assert result["provider"] == "groq"
    assert result["validation"] == "structure_and_language_validated"
    assert len(captured) == 2
    assert captured[0]["max_tokens"] == 8192
    assert captured[1]["max_tokens"] == 8192
    assert "previous response was empty or incomplete" in captured[1]["messages"][-1]["content"]


def test_groq_empty_completion_failure_reports_safe_metadata(monkeypatch, tmp_path):
    from song_builder import lyrics_generation

    monkeypatch.setenv("GROQ_API_KEY", "test-api-key")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({
                "choices": [{"message": {"content": ""}, "finish_reason": "length"}],
                "usage": {"completion_tokens": 4096},
            }).encode()

    calls = []

    def fake_open(request, timeout, provider, operation):
        calls.append(request)
        return FakeResponse()

    monkeypatch.setattr(lyrics_generation, "open_url_with_retry", fake_open)
    with pytest.raises(RuntimeError, match="empty lyric content.*finish_reason='length'.*completion_tokens=4096"):
        generate_lyrics(_brief(), tmp_path / "groq-empty.txt", provider="groq")

    assert len(calls) == 2
    assert "test-api-key" not in str(calls)
