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
