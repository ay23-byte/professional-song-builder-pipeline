"""One-command orchestration for research-led original song creation.

Vocal workflows stop honestly at the configured singing-renderer boundary. They
never substitute speech TTS or synthetic placeholder audio for a sung performance.
"""
from __future__ import annotations

import json
from pathlib import Path

from .brief import SongBrief, load_brief
from .composition import make_arrangement, save_arrangement, write_midi
from .lyric_alignment import align_lyrics_to_melody
from .lyrics_generation import generate_lyrics
from .music_director import direct_music_style
from .music_research import analyze_music_trends
from .pipeline import build_song
from .prosody import analyze_prosody
from .singer_profiles import resolve_singer_profile
from .openutau_bundle import prepare_openutau_bundle


def create_song(
    brief_path: str | Path,
    output_dir: str | Path,
    provider: str = "auto",
    model: str | None = None,
    country: str = "in",
    chart_limit: int = 25,
    timeout: int = 90,
    singer_registry: str | Path | None = None,
    singer_profile: str | None = None,
    check_voicebank_paths: bool = False,
    singing_renderer: str | None = None,
) -> dict:
    """Research, direct, write, compose and render/prepare one original song."""
    if timeout < 1:
        raise ValueError("timeout must be positive")
    if not 1 <= chart_limit <= 100:
        raise ValueError("chart_limit must be between 1 and 100")
    if singer_profile and not singer_registry:
        raise ValueError("singer_profile requires singer_registry")
    source_brief = load_brief(brief_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    research_path = out / "music_research_report.json"

    research = analyze_music_trends(
        source_brief, research_path, country, chart_limit, provider, model,
        timeout=timeout,
    )
    direction = direct_music_style(
        brief_path, research_path, out, provider, model, timeout,
    )
    directed_path = Path(direction["directed_brief_file"])
    directed_data = json.loads(directed_path.read_text(encoding="utf-8"))
    brief = SongBrief.from_dict(directed_data)

    lyrics_result = None
    lyrics_path = out / "lyrics.txt"
    if brief.song_type in {"vocal", "both"}:
        lyrics_result = generate_lyrics(
            brief, lyrics_path, model=model, timeout=timeout,
            provider=provider, research_report=research_path,
        )
        directed_data["lyrics"] = lyrics_result["lyrics"]
        directed_data["lyrics_mode"] = "provided"
        directed_path.write_text(
            json.dumps(directed_data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        brief = SongBrief.from_dict(directed_data)
    else:
        lyrics_path.write_text("[Instrumental]\n", encoding="utf-8")

    result = {
        "workflow": "research_direct_write_compose_render_or_prepare",
        "title": brief.title,
        "song_type": brief.song_type,
        "provider": provider,
        "files": {},
        "stages": {
            "music_research": "completed",
            "music_direction": "completed",
            "lyrics": "completed" if lyrics_result else "not_required",
        },
    }
    result["files"].update({
        "music_research_report": str(research_path),
        "song_direction": direction["direction_file"],
        "directed_brief": str(directed_path),
        "lyrics": str(lyrics_path),
    })

    if brief.song_type == "instrumental":
        built = build_song(brief, out / "song")
        result["stages"].update({
            "composition": "completed",
            "instrumental_render": "completed",
            "singing": "not_required",
            "master": "completed",
        })
        result["build"] = built
        result["files"]["song_package"] = str(out / "song")
        result["workflow_status"] = "instrumental_song_built"
    elif singing_renderer:
        built = build_song(
            brief, out / "song", singing_renderer=singing_renderer,
            renderer_timeout=timeout,
        )
        result["stages"].update({
            "composition": "completed",
            "singing": "renderer_output_validated_format_only",
            "mix_and_master": "completed",
        })
        result["build"] = built
        result["files"]["song_package"] = str(out / "song")
        result["workflow_status"] = "song_package_built_listening_review_required"
    else:
        arrangement = make_arrangement(brief)
        arrangement_path = out / "arrangement.json"
        midi_path = out / "arrangement.mid"
        save_arrangement(arrangement, arrangement_path)
        write_midi(arrangement, midi_path)
        alignment = align_lyrics_to_melody(
            brief.lyrics, arrangement, brief.effective_languages,
        )
        alignment_path = out / "lyric_alignment.json"
        alignment_path.write_text(
            json.dumps(alignment, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        prosody = analyze_prosody(alignment)
        prosody_path = out / "prosody_report.json"
        prosody_path.write_text(
            json.dumps(prosody, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        result["files"].update({
            "arrangement": str(arrangement_path),
            "midi": str(midi_path),
            "lyric_alignment": str(alignment_path),
            "prosody_report": str(prosody_path),
        })
        result["stages"]["composition"] = "completed"
        result["stages"]["singing"] = "blocked_no_singing_renderer_configured"

        if singer_profile:
            selection = resolve_singer_profile(
                singer_registry, singer_profile, brief.effective_languages,
                check_voicebank_paths,
            )
            if selection["engine"] != "openutau-diffsinger":
                raise ValueError(
                    "the selected singer profile is not an OpenUtau DiffSinger profile; "
                    "configure a compatible --singing-renderer instead"
                )
            bundle_path = out / "openutau-render-bundle"
            bundle = prepare_openutau_bundle(
                brief, bundle_path,
                language_singers=selection["language_singers"],
                language_phonemizers=selection["language_phonemizers"],
                singer_profile_metadata=selection,
            )
            result["files"]["openutau_bundle"] = str(bundle_path)
            result["stages"]["singing"] = "score_prepared_not_rendered"
            result["openutau_bundle"] = bundle
            result["workflow_status"] = "vocal_project_prepared_waiting_for_real_singing_render"
        else:
            result["workflow_status"] = "lyrics_and_arrangement_ready_singing_renderer_required"
        result["next_step"] = (
            "Configure a compatible real singing renderer to create the vocal WAV. "
            "A prepared OpenUtau bundle still requires a real render; no singing audio "
            "or finished vocal master has been generated by this workflow."
        )

    result_path = out / "workflow_report.json"
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    result["files"]["workflow_report"] = str(result_path)
    return result
