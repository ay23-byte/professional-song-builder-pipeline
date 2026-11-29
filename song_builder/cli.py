"""Command-line entry point."""
import argparse
import json
import shutil

from .brief import load_brief
from .lyric_alignment import save_lyric_alignment
from .lyrics_generation import generate_lyrics
from .music_director import direct_music_style
from .music_research import analyze_music_trends
from .openutau import export_ustx
from .openutau_bundle import prepare_openutau_bundle
from .openutau_preflight import inspect_openutau_installation
from .pipeline import build_song
from .pronunciation import inspect_pronunciation_coverage
from .prosody import analyze_prosody
from .singer_profiles import inspect_singer_profiles, resolve_singer_profile
from .singing_engines import singing_engine_report
from .singing_runtime_audit import audit_singing_runtime
from .soundfont_preflight import inspect_soundfont
from .soundfont_test import run_soundfont_test
from .track_mixing import mix_openutau_language_tracks
from .vocal_audio_qa import inspect_vocal_audio
from .vocal_preflight import inspect_vocal_readiness
from .workflow import create_song


def main():
    parser = argparse.ArgumentParser(prog="song-builder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    validate = sub.add_parser("validate")
    validate.add_argument("--brief", required=True)
    lyrics = sub.add_parser("generate-lyrics", help="generate original lyrics with local Ollama, Gemini, or Groq")
    lyrics.add_argument("--brief", required=True)
    lyrics.add_argument("--output", required=True, help="lyrics text output path")
    lyrics.add_argument("--model", help="local Ollama model (default: qwen2.5:3b)")
    lyrics.add_argument("--base-url", help="Ollama base URL (default: http://127.0.0.1:11434)")
    lyrics.add_argument("--timeout", type=int, default=300)
    lyrics.add_argument("--provider", choices=["auto", "local", "gemini", "groq"], default="auto")
    lyrics.add_argument("--research-report", help="optional music_research_report.json to guide original creative direction")
    research = sub.add_parser("research-music", help="compare current public music chart trends")
    research.add_argument("--brief", required=True)
    research.add_argument("--output", required=True, help="music_research_report.json output path")
    research.add_argument("--country", default="in", help="Apple Music chart country code (default: in)")
    research.add_argument("--limit", type=int, default=25, help="chart entries to analyze (1..100)")
    research.add_argument("--provider", choices=["auto", "gemini", "groq"], default="auto")
    research.add_argument("--model", help="optional Gemini/Groq model override")
    research.add_argument("--reference-notes", help="UTF-8 text file with your own song-listening notes")
    research.add_argument("--timeout", type=int, default=90)
    director = sub.add_parser("research-and-write", help="research current chart trends, then write an original research-guided song")
    director.add_argument("--brief", required=True)
    director.add_argument("--output", required=True, help="lyrics text output path")
    director.add_argument("--research-output", help="research JSON path (default: music_research_report.json beside lyrics)")
    director.add_argument("--country", default="in")
    director.add_argument("--limit", type=int, default=25)
    director.add_argument("--provider", choices=["auto", "gemini", "groq"], default="auto")
    director.add_argument("--model", help="optional model override for both research and lyric generation")
    director.add_argument("--reference-notes", help="UTF-8 file with your own listening notes")
    director.add_argument("--timeout", type=int, default=90)
    music_director = sub.add_parser(
        "music-director",
        help="automatically select an original style from a validated brief and music research",
    )
    music_director.add_argument("--brief", required=True)
    music_director.add_argument("--research-report", required=True)
    music_director.add_argument("--output", required=True, help="directory for song_direction.json and directed_brief.json")
    music_director.add_argument("--provider", choices=["auto", "gemini", "groq"], default="auto")
    music_director.add_argument("--model", help="optional Gemini/Groq model override")
    music_director.add_argument("--timeout", type=int, default=90)
    alignment = sub.add_parser(
        "align-lyrics",
        help="map estimated lyric syllables onto an existing arrangement melody",
    )
    alignment.add_argument("--brief", required=True, help="brief supplies language tags")
    alignment.add_argument("--lyrics", required=True, help="lyrics text file with optional [Section] headings")
    alignment.add_argument("--arrangement", required=True, help="arrangement.json from a song build")
    alignment.add_argument("--output", required=True, help="lyric_alignment.json output path")
    prosody = sub.add_parser("analyze-prosody", help="diagnose lyric stress and phrase-ending placement")
    prosody.add_argument("--alignment", required=True, help="lyric_alignment.json input")
    prosody.add_argument("--output", required=True, help="prosody_report.json output")
    preflight = sub.add_parser("vocal-preflight")
    preflight.add_argument("--brief", required=True)
    pronunciation = sub.add_parser("pronunciation-check")
    pronunciation.add_argument("--brief", required=True)
    pronunciation.add_argument("--lexicon", required=True, help="user-authored version-1 JSON pronunciation lexicon")
    profiles = sub.add_parser(
        "singer-profiles",
        help="list and validate user-configured singers and language coverage",
    )
    profiles.add_argument("--registry", required=True, help="user-maintained singer_profiles.json")
    profiles.add_argument("--brief", help="optional brief to check exact language coverage")
    profiles.add_argument("--profile", help="optional profile ID to resolve")
    profiles.add_argument("--check-voicebank-paths", action="store_true")
    engines = sub.add_parser("singing-engines")
    sub.add_parser("singing-runtime-audit", help="read-only inventory of the current host for singing-engine feasibility")
    engines.add_argument("--brief", help="optional song brief for requested-language fit analysis")
    soundfont_check = sub.add_parser("soundfont-preflight")
    soundfont_check.add_argument("--soundfont", help="optional SF2 path; defaults to SONG_BUILDER_SOUNDFONT")
    soundfont_test = sub.add_parser("soundfont-test")
    soundfont_test.add_argument("--soundfont", help="optional SF2 path; defaults to SONG_BUILDER_SOUNDFONT")
    soundfont_test.add_argument("--output", required=True, help="path for the rendered test WAV")
    soundfont_test.add_argument("--sample-rate", type=int, default=22050)
    soundfont_test.add_argument("--timeout", type=int, default=120, help="FluidSynth timeout in seconds")
    openutau_check = sub.add_parser("openutau-preflight")
    openutau_check.add_argument("--app-path", help="optional path to OpenUtau.exe or app bundle")
    openutau_check.add_argument("--singers-dir", help="optional OpenUtau Singers directory")
    audio_check = sub.add_parser("vocal-audio-check")
    audio_check.add_argument("--wav", required=True, help="rendered PCM16 vocal WAV")
    audio_check.add_argument("--expected-duration", type=float, help="optional arrangement duration in seconds")
    create = sub.add_parser(
        "create-song",
        help="research, direct, write, compose and render or prepare one original song",
    )
    create.add_argument("--brief", required=True)
    create.add_argument("--output", required=True)
    create.add_argument("--provider", choices=["auto", "gemini", "groq"], default="auto")
    create.add_argument("--model", help="optional model override")
    create.add_argument("--country", default="in")
    create.add_argument("--chart-limit", type=int, default=25)
    create.add_argument("--timeout", type=int, default=90)
    create.add_argument("--singer-registry", help="optional singer profile registry for OpenUtau score preparation")
    create.add_argument("--singer-profile", help="selected OpenUtau singer profile ID")
    create.add_argument("--check-voicebank-paths", action="store_true")
    create.add_argument("--singing-renderer", help="external real singing renderer command template")
    build = sub.add_parser("build")
    build.add_argument("--brief", required=True)
    build.add_argument("--output", required=True)
    build.add_argument("--vocal-wav", help="real rendered 16-bit PCM vocal WAV")
    build.add_argument(
        "--singing-renderer",
        help="external renderer command template; must contain {manifest} and {output}",
    )
    build.add_argument(
        "--renderer-timeout", type=int, default=3600,
        help="external renderer timeout in seconds (default: 3600)",
    )
    bundle = sub.add_parser("prepare-openutau")
    bundle.add_argument("--brief", required=True)
    bundle.add_argument("--output", required=True, help="directory for the render handoff bundle")
    bundle.add_argument("--singer-id", help="default singer ID for a single-language vocal")
    bundle.add_argument("--phonemizer", help="default phonemizer for a single-language vocal")
    bundle.add_argument("--language-singer", action="append", default=[], metavar="LANG=ID")
    bundle.add_argument("--language-phonemizer", action="append", default=[], metavar="LANG=NAME")
    bundle.add_argument("--lexicon", help="optional user-authored pronunciation lexicon JSON")
    bundle.add_argument("--singer-registry", help="optional user-maintained singer profile registry")
    bundle.add_argument("--singer-profile", help="profile ID to select from --singer-registry")
    bundle.add_argument("--check-voicebank-paths", action="store_true")
    track_mix = sub.add_parser("mix-openutau-tracks")
    track_mix.add_argument("--manifest", required=True, help="render-manifest.json from prepare-openutau")
    track_mix.add_argument("--track-wav", action="append", required=True, metavar="LANG=PATH")
    track_mix.add_argument("--output", required=True, help="combined PCM16 vocal WAV")
    track_mix.add_argument("--ceiling-dbfs", type=float, default=-1.0)
    export = sub.add_parser("export-openutau")
    export.add_argument("--brief", required=True)
    export.add_argument("--output", required=True)
    export.add_argument("--singer-id", help="default singer ID for a single-language vocal")
    export.add_argument("--phonemizer", help="default phonemizer for a single-language vocal")
    export.add_argument("--language-singer", action="append", default=[], metavar="LANG=ID", help="language-specific singer ID; repeat for each language")
    export.add_argument("--language-phonemizer", action="append", default=[], metavar="LANG=NAME", help="language-specific phonemizer; repeat for each language")
    args = parser.parse_args()

    def parse_language_map(items, option_name):
        result = {}
        for item in items:
            if "=" not in item:
                parser.error(f"{option_name} entries must use LANG=VALUE")
            language, value = item.split("=", 1)
            language, value = language.strip(), value.strip()
            if not language or not value or language in result:
                parser.error(f"invalid or duplicate {option_name} entry: {item!r}")
            result[language] = value
        return result
    if args.command == "doctor":
        print(json.dumps({
            "python": "ok",
            "ffmpeg": shutil.which("ffmpeg") or "optional/not found",
            "loudness_mastering": "two-pass EBU R128 available" if shutil.which("ffmpeg") else "bypassed (FFmpeg not found)",
            "openutau_project_export": "available (OpenUtau app and licensed voicebank are separate installs)",
            "external_singing_renderer_adapter": "available (requires a separately installed compatible renderer)",
            "bundled_ai_singing_model": "none; no model is downloaded or falsely reported as ready",
        }, indent=2))
    elif args.command == "validate":
        brief = load_brief(args.brief)
        print(json.dumps({
            "valid": True, "title": brief.title, "song_type": brief.song_type,
            "languages": list(brief.effective_languages),
            "duration_seconds": brief.duration_seconds,
        }, indent=2))
    elif args.command == "generate-lyrics":
        try:
            print(json.dumps(generate_lyrics(
                load_brief(args.brief), args.output, args.model, args.base_url, args.timeout, args.provider, args.research_report,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "research-music":
        try:
            from pathlib import Path
            notes = Path(args.reference_notes).read_text(encoding="utf-8") if args.reference_notes else ""
            print(json.dumps(analyze_music_trends(
                load_brief(args.brief), args.output, args.country, args.limit,
                args.provider, args.model, notes, args.timeout,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "research-and-write":
        try:
            from pathlib import Path
            brief = load_brief(args.brief)
            notes = Path(args.reference_notes).read_text(encoding="utf-8") if args.reference_notes else ""
            research_output = args.research_output or str(Path(args.output).with_name("music_research_report.json"))
            research_result = analyze_music_trends(
                brief, research_output, args.country, args.limit,
                args.provider, args.model, notes, args.timeout,
            )
            lyrics_result = generate_lyrics(
                brief, args.output, args.model, None, args.timeout, args.provider,
                research_output,
            )
            print(json.dumps({
                "workflow": "research_then_original_lyrics",
                "research": research_result,
                "lyrics": lyrics_result,
                "singing_audio_generated": False,
                "next_step": "Review lyrics, then compose/align and render with a compatible real singing engine.",
            }, indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "create-song":
        try:
            print(json.dumps(create_song(
                args.brief, args.output, args.provider, args.model,
                args.country, args.chart_limit, args.timeout,
                args.singer_registry, args.singer_profile,
                args.check_voicebank_paths, args.singing_renderer,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError, TypeError) as exc:
            parser.error(str(exc))
    elif args.command == "music-director":
        try:
            print(json.dumps(direct_music_style(
                args.brief, args.research_report, args.output,
                args.provider, args.model, args.timeout,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "align-lyrics":
        try:
            from pathlib import Path
            brief = load_brief(args.brief)
            lyrics_text = Path(args.lyrics).read_text(encoding="utf-8")
            print(json.dumps(save_lyric_alignment(
                lyrics_text, args.arrangement, args.output, brief.effective_languages,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "analyze-prosody":
        try:
            from pathlib import Path
            alignment_data = json.loads(Path(args.alignment).read_text(encoding="utf-8"))
            report = analyze_prosody(alignment_data)
            target = Path(args.output)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            report["output_file"] = str(target)
            print(json.dumps(report, indent=2, ensure_ascii=False))
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "vocal-preflight":
        print(json.dumps(inspect_vocal_readiness(load_brief(args.brief)), indent=2))
    elif args.command == "pronunciation-check":
        print(json.dumps(inspect_pronunciation_coverage(load_brief(args.brief), args.lexicon), indent=2, ensure_ascii=False))
    elif args.command == "singer-profiles":
        try:
            languages = load_brief(args.brief).effective_languages if args.brief else ()
            print(json.dumps(inspect_singer_profiles(
                args.registry, languages, args.profile, args.check_voicebank_paths,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError, StopIteration) as exc:
            parser.error(str(exc))
    elif args.command == "singing-engines":
        brief = load_brief(args.brief) if args.brief else None
        print(json.dumps(singing_engine_report(brief), indent=2, ensure_ascii=False))
    elif args.command == "singing-runtime-audit":
        print(json.dumps(audit_singing_runtime(), indent=2, ensure_ascii=False))
    elif args.command == "soundfont-preflight":
        print(json.dumps(inspect_soundfont(args.soundfont), indent=2, ensure_ascii=False))
    elif args.command == "soundfont-test":
        try:
            print(json.dumps(run_soundfont_test(
                args.soundfont, args.output, args.sample_rate, args.timeout,
            ), indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "openutau-preflight":
        print(json.dumps(inspect_openutau_installation(args.app_path, args.singers_dir), indent=2, ensure_ascii=False))
    elif args.command == "vocal-audio-check":
        if args.expected_duration is not None and args.expected_duration <= 0:
            parser.error("--expected-duration must be positive")
        print(json.dumps(inspect_vocal_audio(args.wav, args.expected_duration), indent=2))
    elif args.command == "prepare-openutau":
        try:
            brief = load_brief(args.brief)
            language_singers = parse_language_map(args.language_singer, "--language-singer")
            language_phonemizers = parse_language_map(args.language_phonemizer, "--language-phonemizer")
            singer_selection = None
            if args.singer_profile:
                if not args.singer_registry:
                    parser.error("--singer-profile requires --singer-registry")
                singer_selection = resolve_singer_profile(
                    args.singer_registry, args.singer_profile,
                    brief.effective_languages, args.check_voicebank_paths,
                )
                if singer_selection["engine"] != "openutau-diffsinger":
                    parser.error("prepare-openutau requires an openutau-diffsinger singer profile")
                for language, singer_id in singer_selection["language_singers"].items():
                    if language in language_singers and language_singers[language] != singer_id:
                        parser.error(f"--language-singer conflicts with singer profile for {language}")
                    language_singers[language] = singer_id
                for language, phonemizer in singer_selection["language_phonemizers"].items():
                    if language in language_phonemizers and language_phonemizers[language] != phonemizer:
                        parser.error(f"--language-phonemizer conflicts with singer profile for {language}")
                    language_phonemizers[language] = phonemizer
            result = prepare_openutau_bundle(
                brief, args.output, args.singer_id, args.phonemizer,
                language_singers, language_phonemizers, args.lexicon, singer_selection,
            )
            result["singer_selection"] = singer_selection
            print(json.dumps(result, indent=2, ensure_ascii=False))
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    elif args.command == "mix-openutau-tracks":
        print(json.dumps(mix_openutau_language_tracks(
            args.manifest,
            [(language, path) for language, path in parse_language_map(
                args.track_wav, "--track-wav"
            ).items()],
            args.output,
            args.ceiling_dbfs,
        ), indent=2, ensure_ascii=False))
    elif args.command == "export-openutau":
        print(json.dumps(export_ustx(
            load_brief(args.brief), args.output, args.singer_id, args.phonemizer,
            parse_language_map(args.language_singer, "--language-singer"),
            parse_language_map(args.language_phonemizer, "--language-phonemizer"),
        ), indent=2))
    else:
        if args.renderer_timeout < 1:
            parser.error("--renderer-timeout must be positive")
        print(json.dumps(build_song(
            load_brief(args.brief), args.output, args.vocal_wav,
            args.singing_renderer, args.renderer_timeout,
        ), indent=2))


if __name__ == "__main__":
    main()
