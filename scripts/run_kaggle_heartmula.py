#!/usr/bin/env python3
"""Dispatch a lyrics-conditioned HeartMuLa render to a free Kaggle GPU kernel.

The remote kernel is private, receives only the generated lyrics/style tags, and
returns the generated MP3 as a Kaggle kernel output. Credentials are read only
from environment variables and are never embedded in the remote source.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


REMOTE_TEMPLATE = r'''from __future__ import annotations
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

def run(args):
    print("+", " ".join(args), flush=True)
    subprocess.run(args, check=True)

lyrics = base64.b64decode("__LYRICS_B64__").decode("utf-8")
tags = base64.b64decode("__TAGS_B64__").decode("utf-8")
duration_ms = int("__DURATION_MS__")
Path("/kaggle/working").mkdir(parents=True, exist_ok=True)
Path("/kaggle/working/lyrics.txt").write_text(lyrics, encoding="utf-8")
Path("/kaggle/working/tags.txt").write_text(tags, encoding="utf-8")

import torch
if not torch.cuda.is_available():
    raise RuntimeError("Kaggle did not allocate a CUDA GPU; refusing CPU fallback.")
print("GPU:", torch.cuda.get_device_name(0), flush=True)
print("CUDA:", torch.version.cuda, flush=True)
# Force a real CUDA kernel launch before downloading multi-gigabyte checkpoints.
probe = torch.randn((256, 256), device="cuda")
_ = probe @ probe
torch.cuda.synchronize()

run([sys.executable, "-m", "pip", "install", "--upgrade", "huggingface_hub"])
run(["git", "clone", "--depth", "1", "https://github.com/HeartMuLa/heartlib.git", "/kaggle/temp/heartlib"])
run([sys.executable, "-m", "pip", "install", "-e", "/kaggle/temp/heartlib"])
# Avoid torchaudio.save(): recent torchaudio delegates to TorchCodec, whose
# native libraries may not match Kaggle's PyTorch/FFmpeg image. Export the
# generated tensor with SoundFile, then encode MP3 with a bundled FFmpeg.
run([sys.executable, "-m", "pip", "install", "--upgrade", "soundfile", "imageio-ffmpeg"])
generation_source = Path("/kaggle/temp/heartlib/src/heartlib/pipelines/music_generation.py")
source_text = generation_source.read_text(encoding="utf-8")
old_save = "        torchaudio.save(save_path, wav.to(torch.float32).cpu(), 48000)"
new_save = "\n".join([
    "        import soundfile as sf",
    "        waveform = wav.to(torch.float32).detach().cpu().numpy()",
    "        if waveform.ndim == 3 and waveform.shape[0] == 1:",
    "            waveform = waveform[0]",
    "        if waveform.ndim == 2:",
    "            waveform = waveform.T",
    "        sf.write(\"/kaggle/working/heartmula_song_raw.wav\", waveform, 48000, subtype=\"PCM_16\")",
])
if source_text.count(old_save) != 1:
    raise RuntimeError(
        "HeartMuLa audio-export patch did not match exactly one upstream save call; "
        "refusing to run with an unpatched TorchCodec export."
    )
generation_source.write_text(source_text.replace(old_save, new_save, 1), encoding="utf-8")
print("Patched HeartMuLa audio export: SoundFile WAV -> bundled FFmpeg MP3.", flush=True)

# The 3B model and codec are Apache-2.0 releases. Download into the notebook's
# working directory so Kaggle includes only the final audio/report as outputs.
run(["hf", "download", "HeartMuLa/HeartMuLaGen", "--local-dir", "/kaggle/temp/ckpt"])
run(["hf", "download", "HeartMuLa/HeartMuLa-oss-3B-happy-new-year",
     "--local-dir", "/kaggle/temp/ckpt/HeartMuLa-oss-3B"])
run(["hf", "download", "HeartMuLa/HeartCodec-oss-20260123",
     "--local-dir", "/kaggle/temp/ckpt/HeartCodec-oss"])

run([
    sys.executable, "/kaggle/temp/heartlib/examples/run_music_generation.py",
    "--model_path=/kaggle/temp/ckpt",
    "--version=3B",
    "--lyrics=/kaggle/working/lyrics.txt",
    "--tags=/kaggle/working/tags.txt",
    "--save_path=/kaggle/working/heartmula_song.mp3",
    "--max_audio_length_ms=" + str(duration_ms),
    "--mula_device=cuda",
    "--codec_device=cuda",
    "--mula_dtype=fp16",
    "--codec_dtype=fp32",
    "--lazy_load=true",
])

raw_audio = Path("/kaggle/working/heartmula_song_raw.wav")
audio = Path("/kaggle/working/heartmula_song.mp3")
if not raw_audio.is_file() or raw_audio.stat().st_size < 10_000:
    raise RuntimeError("HeartMuLa did not produce a non-trivial WAV waveform.")
import imageio_ffmpeg
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_audio),
     "-vn", "-codec:a", "libmp3lame", "-q:a", "2", str(audio)])
if not audio.is_file() or audio.stat().st_size < 10_000:
    raise RuntimeError("FFmpeg did not produce a non-trivial MP3 output.")
# Decode the finished MP3 once to prove the deliverable is readable.
run([ffmpeg, "-v", "error", "-i", str(audio), "-f", "null", "-"])
report = {
    "engine": "HeartMuLa-oss-3B-happy-new-year",
    "model_license": "Apache-2.0",
    "gpu": torch.cuda.get_device_name(0),
    "requested_duration_ms": duration_ms,
    "audio_file": audio.name,
    "audio_bytes": audio.stat().st_size,
    "lyrics_conditioned_generation": True,
    "singing_content_verified": False,
    "language_pronunciation_verified": False,
    "note": "Lyrics-conditioned full-song generation. Human listening and language-specific pronunciation review remain required."
}
Path("/kaggle/working/heartmula_render_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False), flush=True)
'''

def run(command: list[str], *, check: bool = True, timeout: int | None = None) -> str:
    """Run a Kaggle CLI command while streaming logs into GitHub Actions.

    The previous capture_output implementation hid all remote progress until a
    multi-minute command exited, making model downloads look like a hung job.
    """
    print("+", " ".join(command), flush=True)
    try:
        process = subprocess.Popen(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=1,
        )
    except OSError as error:
        raise RuntimeError(f"Could not start command {command[0]!r}: {error}") from error

    lines: list[str] = []
    try:
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            lines.append(line)
            if sum(map(len, lines)) > 200_000:
                lines = lines[-1000:]
        return_code = process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        tail = "".join(lines)[-12000:]
        raise TimeoutError(
            f"Command timed out after {timeout}s: {' '.join(command)}\\n{tail}"
        ) from None

    output = "".join(lines)
    if check and return_code:
        raise RuntimeError(
            f"Command failed ({return_code}): {' '.join(command)}\\n{output[-12000:]}"
        )
    return output


def parse_kernel_status(status_output: str) -> str:
    """Extract Kaggle's terminal/current status instead of substring guessing."""
    match = re.search(
        r"KernelWorkerStatus\.([A-Z_]+)|status\s+['\"]([A-Z_]+)['\"]",
        status_output,
        flags=re.IGNORECASE,
    )
    if match:
        return (match.group(1) or match.group(2)).upper()
    return "UNKNOWN"


def validate_kaggle_credentials(username: str) -> None:
    """Fail before kernel creation unless Kaggle accepts the configured credentials."""
    api_token = os.getenv("KAGGLE_API_TOKEN", "").strip()
    legacy_key = os.getenv("KAGGLE_KEY", "").strip()
    if not username:
        raise RuntimeError(
            "KAGGLE_USERNAME is required to construct the private kernel ID "
            "(username/song-builder-<run-id>). Keep this secret configured even "
            "when authenticating with KAGGLE_API_TOKEN."
        )
    if not api_token and not legacy_key:
        raise RuntimeError(
            "Kaggle credentials are missing. Configure KAGGLE_API_TOKEN "
            "(recommended) or both KAGGLE_USERNAME and KAGGLE_KEY in "
            "Repository Settings > Secrets and variables > Actions."
        )
    try:
        # This authenticated read-only request proves the CLI can access the
        # account before we attempt to create or run a GPU kernel.
        run(["kaggle", "kernels", "list", "--mine", "--page-size", "1"])
    except RuntimeError:
        raise RuntimeError(
            "Kaggle authentication preflight failed. Create a fresh API token "
            "at https://www.kaggle.com/settings/api and save it as the "
            "KAGGLE_API_TOKEN Actions secret. Confirm KAGGLE_USERNAME is the "
            "matching Kaggle account username. The token value is never printed."
        ) from None
    print("Kaggle authentication preflight passed; account access confirmed.", flush=True)


def make_tags(brief: dict) -> str:
    parts = [
        str(brief.get("genre") or "pop"),
        str(brief.get("mood") or "emotional"),
        str(brief.get("vocal_style") or "expressive solo vocals"),
        "full song",
        "clear lead singing",
        "professional studio production",
    ]
    instruments = brief.get("instruments")
    if isinstance(instruments, list):
        parts.extend(str(item) for item in instruments[:8])
    return ",".join(part.strip().replace(",", " ") for part in parts if part.strip())


INLINE_LANGUAGE_MARKER = re.compile(r"\{[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*\}\s*")


def clean_lyrics_for_heartmula(lyrics: str) -> str:
    """Strip Song Builder inline language metadata markers before vocal synthesis."""
    cleaned_lines = []
    for raw_line in lyrics.splitlines():
        without_markers = INLINE_LANGUAGE_MARKER.sub("", raw_line)
        cleaned_lines.append(re.sub(r"[ \t]{2,}", " ", without_markers).strip())
    return "\n".join(cleaned_lines).strip()


def extract_kernel_id(push_output: str, fallback_kernel_id: str) -> str:
    """Use Kaggle's canonical notebook URL slug after a successful push."""
    matches = re.findall(
        r"https?://(?:www\.)?kaggle\.com/code/([A-Za-z0-9_-]+)/([A-Za-z0-9_-]+)",
        push_output,
        flags=re.IGNORECASE,
    )
    if not matches:
        return fallback_kernel_id
    owner, slug = matches[-1]
    expected_owner = fallback_kernel_id.split("/", 1)[0]
    if owner.casefold() != expected_owner.casefold():
        raise RuntimeError(
            "Kaggle push returned a notebook URL for an unexpected owner; "
            "refusing to poll or download another account's kernel."
        )
    return f"{owner}/{slug}"


def make_remote_script(lyrics: str, tags: str, duration_ms: int) -> str:
    lyrics_b64 = base64.b64encode(lyrics.encode("utf-8")).decode("ascii")
    tags_b64 = base64.b64encode(tags.encode("utf-8")).decode("ascii")
    return (
        REMOTE_TEMPLATE.replace("__LYRICS_B64__", lyrics_b64)
        .replace("__TAGS_B64__", tags_b64)
        .replace("__DURATION_MS__", str(duration_ms))
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight-only", action="store_true",
                        help="validate Kaggle authentication without submitting a kernel")
    parser.add_argument("--brief")
    parser.add_argument("--lyrics")
    parser.add_argument("--output-dir")
    parser.add_argument("--run-id")
    parser.add_argument("--duration-seconds", type=int)
    parser.add_argument("--max-wait-seconds", type=int, default=14400)
    parser.add_argument("--queue-wait-seconds", type=int, help="maximum initial GPU queue wait")
    parser.add_argument("--poll-seconds", type=int, default=30)
    args = parser.parse_args()

    if args.max_wait_seconds < 60:
        raise SystemExit("max-wait-seconds must be at least 60.")
    queue_wait = args.max_wait_seconds if args.queue_wait_seconds is None else args.queue_wait_seconds
    if not 1 <= queue_wait <= args.max_wait_seconds:
        raise SystemExit("queue-wait-seconds must be positive and within max-wait-seconds.")
    if args.poll_seconds < 15:
        raise SystemExit("poll-seconds must be at least 15.")

    username = os.getenv("KAGGLE_USERNAME", "").strip()
    try:
        validate_kaggle_credentials(username)
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None
    if args.preflight_only:
        print("Kaggle preflight-only mode: no kernel was submitted.", flush=True)
        return 0
    required = {
        "--brief": args.brief, "--lyrics": args.lyrics, "--output-dir": args.output_dir,
        "--run-id": args.run_id, "--duration-seconds": args.duration_seconds,
    }
    missing = [name for name, value in required.items() if value is None]
    if missing:
        raise SystemExit("Missing required arguments: " + ", ".join(missing))
    if not 30 <= args.duration_seconds <= 600:
        raise SystemExit("duration-seconds must be between 30 and 600.")

    brief = json.loads(Path(args.brief).read_text(encoding="utf-8"))
    lyrics = clean_lyrics_for_heartmula(Path(args.lyrics).read_text(encoding="utf-8"))
    if len(lyrics) < 20:
        raise SystemExit("Generated lyrics are empty or too short for a song render.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Keep the metadata ID and title-derived Kaggle URL slug identical.
    slug = re.sub(r"[^a-z0-9-]+", "-", f"song-builder-heartmula-{args.run_id}".lower()).strip("-")
    kernel_id = f"{username}/{slug}"

    with tempfile.TemporaryDirectory(prefix="heartmula-kaggle-") as temp:
        work = Path(temp)
        (work / "run_song.py").write_text(
            make_remote_script(lyrics, make_tags(brief), args.duration_seconds * 1000),
            encoding="utf-8",
        )
        metadata = {
            "id": kernel_id,
            "title": f"Song Builder HeartMuLa {args.run_id}",
            "code_file": "run_song.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": True,
            "dataset_sources": [],
            "competition_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        }
        (work / "kernel-metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )

        print(f"Submitting private Kaggle GPU kernel: {kernel_id}", flush=True)
        pushed = run([
            "kaggle", "kernels", "push", "-p", str(work),
            "--accelerator", "NvidiaTeslaT4", "--timeout", str(args.max_wait_seconds),
        ])
        print(pushed[-6000:], flush=True)
        # Kaggle may canonicalize the notebook slug from its title. Its own
        # /code/<owner>/<slug> URL is authoritative for status and output calls.
        kernel_id = extract_kernel_id(pushed, kernel_id)
        print(f"Using Kaggle canonical kernel ID: {kernel_id}", flush=True)

        started = time.monotonic()
        deadline = started + args.max_wait_seconds
        queue_deadline = started + queue_wait
        saw_running = False
        last_status = "UNKNOWN"
        while True:
            status = run(["kaggle", "kernels", "status", kernel_id], check=False)
            last_status = parse_kernel_status(status)
            print(f"Kaggle kernel state: {last_status}", flush=True)
            if last_status in {"COMPLETE", "SUCCESS"}:
                break
            if last_status in {"ERROR", "FAILED", "CANCELLED", "CANCEL_ACKNOWLEDGED"}:
                raise RuntimeError(
                    f"Kaggle kernel ended in {last_status}; it did not produce a completed render.\n{status}"
                )
            if last_status == "RUNNING":
                saw_running = True
            now = time.monotonic()
            if last_status == "QUEUED" and not saw_running and now >= queue_deadline:
                raise TimeoutError(
                    f"Kaggle still reports QUEUED after {queue_wait} seconds. "
                    "Check the private kernel before submitting another copy."
                )
            if now >= deadline:
                raise TimeoutError(
                    f"Kaggle GPU render exceeded {args.max_wait_seconds} seconds; "
                    f"last reported state was {last_status}."
                )
            if last_status == "QUEUED":
                print(
                    "Kaggle accepted the kernel but has not allocated a GPU yet; "
                    "continuing to wait within the configured queue window.",
                    flush=True,
                )
            next_deadline = queue_deadline if last_status == "QUEUED" and not saw_running else deadline
            time.sleep(min(args.poll_seconds, next_deadline - now))

        remote_output = work / "remote-output"
        remote_output.mkdir()
        downloaded = run([
            "kaggle", "kernels", "output", kernel_id, "-p", str(remote_output), "-o",
        ])
        print(downloaded[-4000:], flush=True)
        audio_files = list(remote_output.rglob("heartmula_song.mp3"))
        report_files = list(remote_output.rglob("heartmula_render_report.json"))
        if not audio_files:
            listing = sorted(str(path.relative_to(remote_output)) for path in remote_output.rglob("*") if path.is_file())
            raise RuntimeError(
                "Kaggle completed but did not return heartmula_song.mp3. "
                f"Returned files: {listing[:100]}"
            )
        if not report_files:
            raise RuntimeError(
                "Kaggle returned audio but omitted heartmula_render_report.json; "
                "refusing to mark the render stage complete."
            )
        target_audio = output_dir / "heartmula_song.mp3"
        shutil.copy2(audio_files[0], target_audio)
        report = json.loads(report_files[0].read_text(encoding="utf-8"))
        if target_audio.stat().st_size < 10_000:
            raise RuntimeError("Downloaded HeartMuLa MP3 is unexpectedly small.")
        report.update({
            "provider": "Kaggle free GPU notebook",
            "kernel": kernel_id,
            "audio_file": str(target_audio),
            "audio_bytes": target_audio.stat().st_size,
            "human_listening_review_required": True,
        })
        (output_dir / "heartmula_render_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    workflow_report_path = output_dir / "workflow_report.json"
    if workflow_report_path.exists():
        workflow_report = json.loads(workflow_report_path.read_text(encoding="utf-8"))
        workflow_report.setdefault("stages", {})["full_song_generation"] = (
            "lyrics_conditioned_audio_generated_content_review_required"
        )
        workflow_report.setdefault("files", {})["full_song_audio"] = str(target_audio)
        workflow_report["files"]["heartmula_render_report"] = str(
            output_dir / "heartmula_render_report.json"
        )
        workflow_report["workflow_status"] = "full_song_audio_generated_review_required"
        workflow_report["singing_content_verified"] = False
        workflow_report_path.write_text(
            json.dumps(workflow_report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Generated full-song audio: {target_audio}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
