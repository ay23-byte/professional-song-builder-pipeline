"""Command-line entry point."""
import argparse
import json
import shutil

from .brief import load_brief
from .pipeline import build_song


def main():
    parser = argparse.ArgumentParser(prog="song-builder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    validate = sub.add_parser("validate")
    validate.add_argument("--brief", required=True)
    build = sub.add_parser("build")
    build.add_argument("--brief", required=True)
    build.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.command == "doctor":
        print(json.dumps({"python": "ok", "ffmpeg": shutil.which("ffmpeg") or "optional/not found", "gpu": "not required for CPU demo"}, indent=2))
    elif args.command == "validate":
        brief = load_brief(args.brief)
        print(json.dumps({"valid": True, "title": brief.title, "song_type": brief.song_type, "languages": list(brief.effective_languages), "duration_seconds": brief.duration_seconds}, indent=2))
    else:
        print(json.dumps(build_song(load_brief(args.brief), args.output), indent=2))


if __name__ == "__main__":
    main()
