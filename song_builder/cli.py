"""Command-line entry point."""
import argparse
import json
import shutil

from .brief import load_brief
from .openutau import export_ustx
from .pipeline import build_song
from .vocal_preflight import inspect_vocal_readiness


def main():
    parser = argparse.ArgumentParser(prog="song-builder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    validate = sub.add_parser("validate")
    validate.add_argument("--brief", required=True)
    preflight = sub.add_parser("vocal-preflight")
    preflight.add_argument("--brief", required=True)
    build = sub.add_parser("build")
    build.add_argument("--brief", required=True)
    build.add_argument("--output", required=True)
    build.add_argument("--vocal-wav", help="real rendered 16-bit PCM vocal WAV (required for vocal/both)")
    export = sub.add_parser("export-openutau")
    export.add_argument("--brief", required=True)
    export.add_argument("--output", required=True)
    export.add_argument("--singer-id", required=True)
    export.add_argument("--phonemizer", required=True)
    args = parser.parse_args()
    if args.command == "doctor":
        print(json.dumps({
            "python": "ok",
            "ffmpeg": shutil.which("ffmpeg") or "optional/not found",
            "loudness_mastering": "two-pass EBU R128 available" if shutil.which("ffmpeg") else "bypassed (FFmpeg not found)",
            "openutau_project_export": "available (OpenUtau app and licensed voicebank are separate installs)",
            "automatic_singing_wav_synthesis": "not implemented; real external vocal WAV required",
        }, indent=2))
    elif args.command == "validate":
        brief = load_brief(args.brief)
        print(json.dumps({
            "valid": True, "title": brief.title, "song_type": brief.song_type,
            "languages": list(brief.effective_languages),
            "duration_seconds": brief.duration_seconds,
        }, indent=2))
    elif args.command == "vocal-preflight":
        print(json.dumps(inspect_vocal_readiness(load_brief(args.brief)), indent=2))
    elif args.command == "export-openutau":
        print(json.dumps(export_ustx(
            load_brief(args.brief), args.output, args.singer_id, args.phonemizer,
        ), indent=2))
    else:
        print(json.dumps(build_song(load_brief(args.brief), args.output, args.vocal_wav), indent=2))


if __name__ == "__main__":
    main()
