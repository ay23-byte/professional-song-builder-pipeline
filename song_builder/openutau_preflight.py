"""Read-only OpenUtau/DiffSinger local installation preflight."""
from __future__ import annotations

import os
import platform
from pathlib import Path


def _default_openutau_paths() -> list[Path]:
    candidates: list[Path] = []
    if platform.system() == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.append(Path(local_app_data) / "Programs" / "OpenUtau" / "OpenUtau.exe")
        candidates.extend([
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "OpenUtau" / "OpenUtau.exe",
            Path.home() / "Documents" / "OpenUtau" / "OpenUtau.exe",
        ])
    elif platform.system() == "Darwin":
        candidates.append(Path("/Applications/OpenUtau.app"))
    else:
        candidates.extend([Path("/usr/bin/OpenUtau"), Path.home() / "OpenUtau" / "OpenUtau"])
    return candidates


def _default_singer_dirs(app_path: Path | None) -> list[Path]:
    candidates: list[Path] = []
    if app_path and app_path.is_file():
        candidates.append(app_path.parent / "Singers")
    if platform.system() == "Windows":
        candidates.append(Path.home() / "Documents" / "OpenUtau" / "Singers")
    elif platform.system() == "Darwin":
        candidates.append(Path.home() / "Library" / "Application Support" / "OpenUtau" / "Singers")
    else:
        candidates.append(Path.home() / ".local" / "share" / "OpenUtau" / "Singers")
    return candidates


def inspect_openutau_installation(
    app_path: str | None = None,
    singers_dir: str | None = None,
) -> dict:
    """Inspect explicit/default install paths without launching apps or changing files."""
    app_candidates = [Path(app_path).expanduser()] if app_path else _default_openutau_paths()
    found_app = next((path for path in app_candidates if path.exists()), None)
    singer_candidates = (
        [Path(singers_dir).expanduser()] if singers_dir
        else _default_singer_dirs(found_app)
    )
    found_singers = next((path for path in singer_candidates if path.is_dir()), None)

    singers = []
    if found_singers:
        for folder in sorted(found_singers.iterdir(), key=lambda item: item.name.casefold()):
            if not folder.is_dir():
                continue
            character_txt = folder / "character.txt"
            character_yaml = folder / "character.yaml"
            if not character_txt.is_file() and not character_yaml.is_file():
                continue
            yaml_text = ""
            if character_yaml.is_file():
                try:
                    yaml_text = character_yaml.read_text(encoding="utf-8", errors="replace").lower()
                except OSError:
                    yaml_text = ""
            singers.append({
                "folder": folder.name,
                "path": str(folder),
                "character_txt_present": character_txt.is_file(),
                "character_yaml_present": character_yaml.is_file(),
                "diffsinger_marker_in_character_yaml": "diffsinger" in yaml_text,
                "language_support": "unknown; inspect the singer's own documentation",
                "license": "unknown; inspect the singer's own license and usage terms",
            })

    app_found = found_app is not None
    singers_found = found_singers is not None
    diffsinger_marked = any(item["diffsinger_marker_in_character_yaml"] for item in singers)
    return {
        "inspection": "read-only; no software, models, or voicebanks downloaded or modified",
        "operating_system": platform.system(),
        "openutau": {
            "found": app_found,
            "path": str(found_app) if found_app else None,
            "checked_paths": [str(path) for path in app_candidates],
        },
        "singer_directory": {
            "found": singers_found,
            "path": str(found_singers) if found_singers else None,
            "checked_paths": [str(path) for path in singer_candidates],
        },
        "singers": singers,
        "summary": {
            "singer_count": len(singers),
            "diffsinger_marker_count": sum(item["diffsinger_marker_in_character_yaml"] for item in singers),
            "openutau_installation_detected": app_found,
            "voicebank_inventory_detected": singers_found,
            "diffsinger_voicebank_marker_detected": diffsinger_marked,
            "ready_to_render": False,
            "reason": (
                "File presence cannot verify that OpenUtau launches, a DiffSinger model/vocoder "
                "loads, the phonemizer matches the lyrics, or a real sung WAV can be rendered. "
                "Render a short project in the OpenUtau GUI and audition it."
            ),
        },
        "next_steps": [
            "Install the current OpenUtau Windows x64 build and required .NET runtime if prompted.",
            "Install a licensed DiffSinger singer and its required vocoder using the singer's own instructions.",
            "Confirm the singer's documented language and phonemizer support; Hindi/Hinglish are not inferred.",
            "Open a short exported USTX in OpenUtau, render a WAV, and listen for actual singing and pronunciation.",
        ],
    }
