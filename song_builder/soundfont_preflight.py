"""Read-only checks for a user-supplied FluidSynth SoundFont setup."""
import os
import pathlib
import shutil
import subprocess


def inspect_soundfont(soundfont_path=None):
    """Inspect basic SF2/FluidSynth prerequisites without rendering or modifying files."""
    configured_path = soundfont_path or os.environ.get("SONG_BUILDER_SOUNDFONT")
    executable = shutil.which("fluidsynth")
    report = {
        "inspection": "read-only; no download, installation, rendering, or file mutation",
        "fluidsynth": {"found": bool(executable), "executable": executable},
        "soundfont": {
            "configured": bool(configured_path),
            "path": str(configured_path) if configured_path else None,
            "found": False,
            "format": "unknown",
            "size_bytes": None,
            "valid_container": False,
            "license": "not inspected; user must verify usage rights",
        },
        "summary": {
            "basic_prerequisites_present": False,
            "render_test_performed": False,
            "render_ready": False,
        },
        "limitations": [
            "A valid SF2 container does not prove that its presets are suitable for this arrangement.",
            "This check does not invoke FluidSynth to render a test MIDI.",
            "Voice quality, instrument mapping, balance, and licensing require separate verification.",
        ],
    }
    if configured_path:
        path = pathlib.Path(configured_path).expanduser()
        if path.is_file():
            details = report["soundfont"]
            details["found"] = True
            details["path"] = str(path.resolve())
            details["size_bytes"] = path.stat().st_size
            try:
                with path.open("rb") as stream:
                    header = stream.read(12)
                if len(header) == 12 and header[:4] == b"RIFF" and header[8:12] == b"sfbk":
                    details["format"] = "SF2"
                    details["valid_container"] = True
                elif header.startswith(b"OggS"):
                    details["format"] = "SF3"
                    details["valid_container"] = False
                else:
                    details["format"] = "unrecognized"
            except OSError as exc:
                details["read_error"] = str(exc)
        else:
            report["soundfont"]["path"] = str(path)
            report["soundfont"]["error"] = "file_not_found"
    if executable:
        try:
            result = subprocess.run(
                [executable, "--version"], capture_output=True, text=True,
                timeout=5, check=False,
            )
            version_text = (result.stdout or result.stderr).strip()
            report["fluidsynth"]["version_output"] = version_text[:300]
            report["fluidsynth"]["version_check_exit_code"] = result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            report["fluidsynth"]["version_check_error"] = str(exc)
    ready = bool(
        executable
        and report["soundfont"]["found"]
        and report["soundfont"]["valid_container"]
    )
    report["summary"]["basic_prerequisites_present"] = ready
    # Deliberately never equate static inspection with a successful audio render.
    return report
