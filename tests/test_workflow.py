import json

import pytest

from song_builder.workflow import create_song


def _brief(song_type="vocal"):
    return {
        "title": "Nayi Subah",
        "theme": "Hope after heartbreak",
        "genre": "pop",
        "mood": "hopeful",
        "song_type": song_type,
        "lyrics_mode": "generate" if song_type != "instrumental" else "instrumental",
        "languages": ["hi", "en", "hi-Latn"] if song_type != "instrumental" else ["hi"],
        "code_switching": song_type != "instrumental",
        "duration_seconds": 180,
    }


def _lyrics():
    return (
        "[Verse 1]\n{hi}दिल से नई राह\n"
        "[Chorus]\n{en}we will rise again\n"
        "[Verse 2]\n{hi-Latn}sapna sach hoga\n"
        "[Chorus]\n{hi}हम साथ चलें"
    )


def _mock_stages(monkeypatch, tmp_path, song_type="vocal"):
    from song_builder import workflow

    brief_path = tmp_path / "brief.json"
    brief_path.write_text(json.dumps(_brief(song_type)), encoding="utf-8")

    def research(brief, output, *args, **kwargs):
        target = tmp_path / "out" / "music_research_report.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("{}", encoding="utf-8")
        return {"output_file": str(target)}

    def direction(source, research_report, output_dir, *args, **kwargs):
        output = tmp_path / "out"
        output.mkdir(exist_ok=True)
        data = _brief(song_type)
        target = output / "directed_brief.json"
        target.write_text(json.dumps(data), encoding="utf-8")
        return {
            "direction_file": str(output / "song_direction.json"),
            "directed_brief_file": str(target),
        }

    def lyrics(brief, output, **kwargs):
        target = tmp_path / "out" / "lyrics.txt"
        target.write_text(_lyrics(), encoding="utf-8")
        return {"lyrics": _lyrics(), "output_file": str(target)}

    monkeypatch.setattr(workflow, "analyze_music_trends", research)
    monkeypatch.setattr(workflow, "direct_music_style", direction)
    monkeypatch.setattr(workflow, "generate_lyrics", lyrics)
    return brief_path


def test_vocal_workflow_generates_lyrics_and_arrangement_but_never_fakes_singing(
    monkeypatch, tmp_path
):
    brief_path = _mock_stages(monkeypatch, tmp_path)
    result = create_song(brief_path, tmp_path / "out")
    assert result["workflow_status"] == "lyrics_and_arrangement_ready_singing_renderer_required"
    assert result["stages"]["music_research"] == "completed"
    assert result["stages"]["music_direction"] == "completed"
    assert result["stages"]["lyrics"] == "completed"
    assert result["stages"]["composition"] == "completed"
    assert result["stages"]["singing"] == "blocked_no_singing_renderer_configured"
    assert (tmp_path / "out" / "arrangement.mid").is_file()
    assert (tmp_path / "out" / "lyric_alignment.json").is_file()
    assert (tmp_path / "out" / "prosody_report.json").is_file()
    assert not (tmp_path / "out" / "song" / "master.wav").exists()


def test_instrumental_workflow_builds_without_requesting_lyrics(monkeypatch, tmp_path):
    from song_builder import workflow

    brief_path = _mock_stages(monkeypatch, tmp_path, "instrumental")
    calls = []
    monkeypatch.setattr(workflow, "build_song", lambda *args, **kwargs: calls.append(args) or {
        "production_status": "synthesized_instrumental_preview"
    })
    result = create_song(brief_path, tmp_path / "out")
    assert result["workflow_status"] == "instrumental_song_built"
    assert result["stages"]["lyrics"] == "not_required"
    assert result["stages"]["singing"] == "not_required"
    assert len(calls) == 1


def test_external_renderer_is_passed_to_song_builder(monkeypatch, tmp_path):
    from song_builder import workflow

    brief_path = _mock_stages(monkeypatch, tmp_path)
    captured = {}
    def fake_build(brief, output, **kwargs):
        captured.update(kwargs)
        return {"production_status": "assembled_with_external_singing_renderer"}
    monkeypatch.setattr(workflow, "build_song", fake_build)
    result = create_song(
        brief_path, tmp_path / "out",
        singing_renderer="python renderer.py --manifest {manifest} --output {output}",
        timeout=123,
    )
    assert captured["singing_renderer"].startswith("python renderer.py")
    assert captured["renderer_timeout"] == 123
    assert result["workflow_status"] == "song_package_built_listening_review_required"


def test_singer_profile_requires_registry(monkeypatch, tmp_path):
    brief_path = _mock_stages(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="requires singer_registry"):
        create_song(brief_path, tmp_path / "out", singer_profile="my-singer")


def test_create_song_end_to_end_with_http_level_auto_provider_and_chart_fallback(
    monkeypatch, tmp_path
):
    brief_path = tmp_path / "song_brief.json"
    brief_path.write_text(json.dumps({
        "title": "Nayi Udaan",
        "theme": "A fresh start after difficult times",
        "genre": "indian-fusion",
        "mood": "hopeful",
        "language": "multilingual",
        "languages": ["hi", "en", "hi-Latn"],
        "code_switching": True,
        "bpm": 96,
        "duration_seconds": 180,
        "key": "C",
        "song_type": "vocal",
        "lyrics_mode": "generate",
        "lyrics": "",
        "vocal_style": "natural",
        "time_signature": "4/4",
        "lyric_alignment": "word",
    }), encoding="utf-8")

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")

    research_json = {
        "trend_summary": "Chart endpoint unavailable; recommendations rely on the brief.",
        "common_patterns": ["No chart metadata analyzed."],
        "lyric_storytelling_patterns": ["Insufficient lyric evidence."],
        "arrangement_patterns": ["Dynamic build is a genre-level hypothesis."],
        "recommended_direction": ["Combine intimate verses with an uplifting multilingual chorus."],
        "originality_guardrails": ["Avoid referencing existing songs or artists."],
        "confidence_limitations": ["No public chart snapshot was available."],
    }
    direction_json = {
        "genre": "indian-fusion",
        "mood": "hopeful",
        "bpm": 102,
        "key": "D",
        "time_signature": "4/4",
        "arrangement_concept": ["gentle acoustic intro", "soaring multilingual chorus"],
        "creative_rationale": "Warm hopeful progression fits the fresh-start theme.",
    }
    lyrics_json = {
        "title": "Nayi Udaan",
        "language_plan": ["hi", "en", "hi-Latn"],
        "sections": [
            {"name": "Verse 1", "lyrics": "{hi}अंधेरों के बाद नई सुबह आई"},
            {"name": "Chorus", "lyrics": "{hi}नई उड़ान है {en}we rise into the sky"},
            {"name": "Verse 2", "lyrics": "{hi-Latn}har kadam pe ab hausla hai naya"},
            {"name": "Final Chorus", "lyrics": "{hi}नई उड़ान है {en}we rise into the sky"},
        ],
    }
    seen_urls = []

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(self._payload, ensure_ascii=False).encode("utf-8")

    def fake_urlopen(request, timeout=None):
        url = request.full_url
        seen_urls.append(url)
        if "applemarketingtools.com" in url:
            raise TimeoutError("chart timed out")
        body = json.loads(request.data.decode("utf-8"))
        prompt_text = json.dumps(body)
        if "arrangement_concept" in prompt_text:
            payload = direction_json
        elif "language_plan" in prompt_text:
            payload = lyrics_json
        else:
            payload = research_json
        return FakeResponse({
            "candidates": [{"content": {"parts": [{"text": json.dumps(payload, ensure_ascii=False)}]}}]
        })

    monkeypatch.setattr("song_builder.api_resilience.time.sleep", lambda *_: None)
    monkeypatch.setattr("song_builder.api_resilience.urllib.request.urlopen", fake_urlopen)
    out = tmp_path / "song"
    result = create_song(brief_path, out, provider="auto", model=None, timeout=30)
    assert result["workflow_status"] == "lyrics_and_arrangement_ready_singing_renderer_required"
    assert all("/models/None:" not in url for url in seen_urls)
    assert (out / "directed_brief.json").is_file()
    assert (out / "lyrics.txt").is_file()
    assert (out / "workflow_report.json").is_file()

