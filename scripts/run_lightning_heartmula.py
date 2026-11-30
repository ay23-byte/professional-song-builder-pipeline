#!/usr/bin/env python3
"""Render HeartMuLa on an optional Lightning AI T4 Studio.

Lightning is a secondary execution provider. It uses the same upstream HeartMuLa
runtime and audio-export patch as the Kaggle path; it never substitutes TTS.
The caller must explicitly configure Lightning credentials and a Teamspace slug.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path


def load_kaggle_helpers():
    """Reuse the single maintained HeartMuLa remote runtime template."""
    helper_path = Path(__file__).with_name("run_kaggle_heartmula.py")
    spec = importlib.util.spec_from_file_location("run_kaggle_heartmula", helper_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the shared HeartMuLa runtime template.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_lightning_credentials() -> tuple[str, str]:
    """Require non-interactive Lightning auth and an explicit Teamspace."""
    api_key = os.getenv("LIGHTNING_API_KEY", "").strip()
    user_id = os.getenv("LIGHTNING_USER_ID", "").strip()
    teamspace = os.getenv("LIGHTNING_TEAMSPACE", "").strip()
    missing = [
        name for name, value in (
            ("LIGHTNING_API_KEY", api_key),
            ("LIGHTNING_USER_ID", user_id),
            ("LIGHTNING_TEAMSPACE", teamspace),
        ) if not value
    ]
    if missing:
        raise RuntimeError(
            "Lightning provider is not configured. Add these repository Actions "
            "secrets to enable the optional free-credit GPU path: "
            + ", ".join(missing)
            + ". LIGHTNING_TEAMSPACE must be the owner/teamspace slug shown in Lightning."
        )
    if "/" not in teamspace or any(part.strip() != part or not part for part in teamspace.split("/", 1)):
        raise RuntimeError(
            "LIGHTNING_TEAMSPACE must use the owner/teamspace format, not a display name."
        )
    return teamspace, user_id


def make_lightning_remote_script(lyrics: str, tags: str, duration_ms: int) -> str:
    """Adapt the tested Kaggle source template to a Lightning Studio filesystem."""
    helpers = load_kaggle_helpers()
    source = helpers.make_remote_script(lyrics, tags, duration_ms)
    source = source.replace(
        "/kaggle/working",
        "/teamspace/studios/this_studio/heartmula_output",
    )
    source = source.replace(
        "/kaggle/temp",
        "/tmp/song-builder-heartmula/temp",
    )
    source = source.replace("/kaggle", "/tmp/song-builder-heartmula")
    if "/kaggle/" in source:
        raise RuntimeError("The Lightning remote script still contains Kaggle-only paths.")
    return source


def render_with_lightning(
    *,
    brief_path: Path,
    lyrics_path: Path,
    output_dir: Path,
    run_id: str,
    duration_seconds: int,
) -> Path:
    """Start a bounded T4 Studio, render, download, then always stop the Studio."""
    try:
        from lightning_sdk import Machine, Studio
    except ImportError as exc:
        raise RuntimeError(
            "Lightning SDK is not installed. Install it with "
            "python -m pip install --upgrade lightning-sdk."
        ) from exc

    teamspace, _ = validate_lightning_credentials()
    helpers = load_kaggle_helpers()
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    lyrics = helpers.clean_lyrics_for_heartmula(
        lyrics_path.read_text(encoding="utf-8")
    )
    if len(lyrics) < 20:
        raise RuntimeError("Generated lyrics are empty or too short for a song render.")
    if not 30 <= duration_seconds <= 600:
        raise RuntimeError("duration-seconds must be between 30 and 600.")

    output_dir.mkdir(parents=True, exist_ok=True)
    safe_run_id = re.sub(r"[^a-zA-Z0-9-]+", "-", run_id).strip("-")[:32] or "run"
    studio_name = f"song-builder-{safe_run_id}".lower()
    remote_script = output_dir / "lightning_heartmula_run.py"
    remote_script.write_text(
        make_lightning_remote_script(
            lyrics,
            helpers.make_tags(brief),
            duration_seconds * 1000,
        ),
        encoding="utf-8",
    )

    studio = Studio(name=studio_name, teamspace=teamspace)
    started = False
    try:
        print(
            "Starting optional Lightning AI T4 Studio. This uses available free "
            "account credits; GPU allocation is not guaranteed.",
            flush=True,
        )
        studio.start(machine=Machine.T4, max_runtime=5400)
        started = True
        studio.upload_file(str(remote_script), remote_path="lightning_heartmula_run.py")
        print("Uploaded HeartMuLa render script to Lightning Studio.", flush=True)
        result = studio.run("python lightning_heartmula_run.py")
        if result:
            print(result[-12000:], flush=True)

        remote_output = "/teamspace/studios/this_studio/heartmula_output"
        target_audio = output_dir / "heartmula_song.mp3"
        target_report = output_dir / "heartmula_render_report.json"
        studio.download_file(
            f"{remote_output}/heartmula_song.mp3",
            file_path=str(target_audio),
        )
        studio.download_file(
            f"{remote_output}/heartmula_render_report.json",
            file_path=str(target_report),
        )
        if not target_audio.is_file() or target_audio.stat().st_size < 10_000:
            raise RuntimeError("Lightning completed without a valid HeartMuLa MP3.")
        if not target_report.is_file():
            raise RuntimeError("Lightning completed but omitted the HeartMuLa render report.")

        report = json.loads(target_report.read_text(encoding="utf-8"))
        report.update({
            "provider": "Lightning AI free-credit T4 Studio",
            "studio": studio_name,
            "audio_file": str(target_audio),
            "audio_bytes": target_audio.stat().st_size,
            "human_listening_review_required": True,
        })
        target_report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        workflow_report_path = output_dir / "workflow_report.json"
        if workflow_report_path.exists():
            workflow_report = json.loads(
                workflow_report_path.read_text(encoding="utf-8")
            )
            workflow_report.setdefault("stages", {})["full_song_generation"] = (
                "lyrics_conditioned_audio_generated_content_review_required"
            )
            workflow_report.setdefault("files", {})["full_song_audio"] = str(target_audio)
            workflow_report["files"]["heartmula_render_report"] = str(target_report)
            workflow_report["workflow_status"] = (
                "full_song_audio_generated_review_required"
            )
            workflow_report["singing_content_verified"] = False
            workflow_report_path.write_text(
                json.dumps(workflow_report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        print(f"Generated full-song audio with Lightning: {target_audio}", flush=True)
        return target_audio
    finally:
        if started:
            try:
                studio.stop()
                print("Lightning Studio stopped to release the GPU.", flush=True)
            except Exception as stop_error:
                print(
                    f"::warning::Could not confirm Lightning Studio shutdown: {stop_error}",
                    flush=True,
                )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--brief", required=True)
    parser.add_argument("--lyrics", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--duration-seconds", required=True, type=int)
    args = parser.parse_args()

    try:
        validate_lightning_credentials()
        render_with_lightning(
            brief_path=Path(args.brief),
            lyrics_path=Path(args.lyrics),
            output_dir=Path(args.output_dir),
            run_id=args.run_id,
            duration_seconds=args.duration_seconds,
        )
    except Exception as exc:
        print(f"::error::Lightning HeartMuLa provider failed: {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
