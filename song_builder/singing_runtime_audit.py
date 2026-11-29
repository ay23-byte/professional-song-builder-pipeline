"""Read-only inventory of a GitHub runner for real singing-renderer feasibility.

This command never downloads models, executes configured renderer commands, or
claims that installed speech/audio packages can synthesize singing.
"""
from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path


def _command_version(command: str, args: list[str]) -> dict:
    executable = shutil.which(command)
    if not executable:
        return {"available": False}
    try:
        result = subprocess.run(
            [executable, *args], capture_output=True, text=True, timeout=8, check=False
        )
        output = (result.stdout or result.stderr).strip().splitlines()
        return {
            "available": True,
            "path": executable,
            "version": output[0][:240] if output else "version-unreported",
            "returncode": result.returncode,
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": True, "path": executable, "probe_error": type(exc).__name__}


def audit_singing_runtime() -> dict:
    """Return a privacy-conscious, read-only inventory of the current runner."""
    cpu_count = os.cpu_count()
    memory_bytes = None
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                memory_bytes = int(line.split()[1]) * 1024
                break
    disk = shutil.disk_usage(Path.cwd())
    modules = (
        "torch", "torchaudio", "onnxruntime", "onnxruntime_directml",
        "transformers", "diffusers", "openutau", "librosa", "soundfile",
    )
    module_status = {name: importlib.util.find_spec(name) is not None for name in modules}
    commands = {
        "ffmpeg": _command_version("ffmpeg", ["-version"]),
        "fluidsynth": _command_version("fluidsynth", ["--version"]),
        "dotnet": _command_version("dotnet", ["--info"]),
        "ollama": _command_version("ollama", ["--version"]),
        "nvidia_smi": _command_version("nvidia-smi", ["--query-gpu=name,memory.total", "--format=csv,noheader"]),
    }
    candidate_assets = {
        "openutau_install_dir_configured": bool(os.getenv("OPENUTAU_HOME")),
        "diff singer_checkpoint_configured": bool(os.getenv("DIFFSINGER_CHECKPOINT")),
        "voicebank_dir_configured": bool(os.getenv("SONG_BUILDER_VOICEBANK_DIR")),
        "renderer_secret_configured": bool(os.getenv("SONG_BUILDER_SINGING_RENDERER")),
    }
    gpu = commands["nvidia_smi"]["available"] and commands["nvidia_smi"].get("returncode") == 0
    return {
        "schema_version": 1,
        "purpose": "runner_inventory_not_singing_qualification",
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "cpu_count": cpu_count,
            "memory_bytes": memory_bytes,
            "working_disk_free_bytes": disk.free,
        },
        "accelerators": {
            "nvidia_smi_available": gpu,
            "gpu_probe": commands["nvidia_smi"],
            "note": "No GPU is inferred from a package import; NVIDIA visibility is checked separately.",
        },
        "commands": commands,
        "python_modules": module_status,
        "configured_assets": candidate_assets,
        "assessment": {
            "automatic_singing_ready": False,
            "reason": "An inventory cannot prove that a compatible singing model, voicebank, phonemizer, or renderer is runnable.",
            "speech_tts_is_singing": False,
            "next_gate": "Run the renderer qualification workflow and listen to its output; a valid WAV alone is not proof of singing.",
        },
    }


def main() -> None:
    print(json.dumps(audit_singing_runtime(), indent=2))


if __name__ == "__main__":
    main()
