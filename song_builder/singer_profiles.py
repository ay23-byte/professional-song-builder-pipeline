"""User-controlled singer/voicebank profiles for reproducible language routing."""
from __future__ import annotations

import json
import re
from pathlib import Path

PROFILE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def load_singer_registry(path: str | Path) -> dict:
    try:
        registry = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"singer registry is not valid JSON: {error}") from error
    if not isinstance(registry, dict) or set(registry) != {"schema_version", "profiles"}:
        raise ValueError("singer registry must contain exactly schema_version and profiles")
    if registry["schema_version"] != 1:
        raise ValueError("unsupported singer registry schema_version; expected 1")
    if not isinstance(registry["profiles"], list):
        raise ValueError("singer registry profiles must be a list")
    seen = set()
    for profile in registry["profiles"]:
        _validate_profile(profile)
        if profile["id"] in seen:
            raise ValueError(f"duplicate singer profile id: {profile['id']}")
        seen.add(profile["id"])
    return registry


def _validate_profile(profile: dict) -> None:
    expected = {"id", "name", "engine", "tracks", "license_name", "license_url", "notes"}
    if not isinstance(profile, dict) or set(profile) != expected:
        raise ValueError(f"each singer profile must contain exactly: {', '.join(sorted(expected))}")
    if not isinstance(profile["id"], str) or not PROFILE_ID.fullmatch(profile["id"]):
        raise ValueError("singer profile id must be a 2..64 character lowercase slug")
    for field in ("name", "license_name", "notes"):
        if not isinstance(profile[field], str) or not profile[field].strip():
            raise ValueError(f"singer profile {field} must be non-empty text")
    if profile["engine"] not in {"openutau-diffsinger", "external"}:
        raise ValueError("singer profile engine must be openutau-diffsinger or external")
    if not isinstance(profile["license_url"], str):
        raise ValueError("singer profile license_url must be text (empty if not available)")
    if not isinstance(profile["tracks"], list) or not profile["tracks"]:
        raise ValueError("singer profile must define at least one language track")
    languages = set()
    for track in profile["tracks"]:
        required = {"language", "singer_id", "phonemizer", "voicebank_path"}
        if not isinstance(track, dict) or set(track) != required:
            raise ValueError("each singer track must contain language, singer_id, phonemizer, and voicebank_path")
        for field in required:
            if not isinstance(track[field], str) or not track[field].strip():
                raise ValueError(f"singer track {field} must be non-empty text")
        if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", track["language"]):
            raise ValueError(f"invalid singer track language tag: {track['language']!r}")
        if track["language"] in languages:
            raise ValueError(f"duplicate language track in singer profile: {track['language']}")
        languages.add(track["language"])


def resolve_singer_profile(
    registry_path: str | Path,
    profile_id: str,
    requested_languages: tuple[str, ...] | list[str],
    check_voicebank_paths: bool = False,
) -> dict:
    registry = load_singer_registry(registry_path)
    profile = next((item for item in registry["profiles"] if item["id"] == profile_id), None)
    if profile is None:
        available = ", ".join(item["id"] for item in registry["profiles"]) or "(none)"
        raise ValueError(f"unknown singer profile {profile_id!r}; available profiles: {available}")
    tracks = {item["language"]: item for item in profile["tracks"]}
    missing = sorted(set(requested_languages) - set(tracks))
    if missing:
        raise ValueError(
            f"singer profile {profile_id!r} has no exact language track for: {', '.join(missing)}"
        )
    selected = [tracks[language] for language in requested_languages]
    path_checks = []
    if check_voicebank_paths:
        for track in selected:
            exists = Path(track["voicebank_path"]).expanduser().exists()
            path_checks.append({
                "language": track["language"], "path": track["voicebank_path"],
                "exists": exists,
            })
        missing_paths = [item["language"] for item in path_checks if not item["exists"]]
        if missing_paths:
            raise ValueError(
                "voicebank path does not exist for language(s): " + ", ".join(missing_paths)
            )
    return {
        "profile_id": profile["id"],
        "name": profile["name"],
        "engine": profile["engine"],
        "license_name": profile["license_name"],
        "license_url": profile["license_url"],
        "notes": profile["notes"],
        "tracks": selected,
        "language_singers": {item["language"]: item["singer_id"] for item in selected},
        "language_phonemizers": {item["language"]: item["phonemizer"] for item in selected},
        "voicebank_path_checks": path_checks,
        "selection_status": "profile_resolved_paths_checked" if check_voicebank_paths else "profile_resolved_paths_not_checked",
        "rendering_verified": False,
        "limitations": [
            "A profile is user-authored configuration, not proof that a singer or phonemizer loads.",
            "Language tags are matched exactly; aliases such as hi-Latn must be explicitly configured.",
            "Voicebank paths existing on disk do not prove model, vocoder, license, or pronunciation compatibility.",
            "Actual singing must be rendered and auditioned before a profile is considered production-ready.",
        ],
    }


def inspect_singer_profiles(
    registry_path: str | Path,
    requested_languages: tuple[str, ...] | list[str] = (),
    profile_id: str | None = None,
    check_voicebank_paths: bool = False,
) -> dict:
    registry = load_singer_registry(registry_path)
    profiles = registry["profiles"]
    if profile_id:
        selected_profile = next((item for item in profiles if item["id"] == profile_id), None)
        if selected_profile is None:
            raise ValueError(f"unknown singer profile {profile_id!r}")
        resolved = resolve_singer_profile(
            registry_path, profile_id, requested_languages or
            tuple(item["language"] for item in selected_profile["tracks"]),
            check_voicebank_paths,
        )
        selected = [resolved]
    else:
        selected = []
        for profile in profiles:
            languages = [item["language"] for item in profile["tracks"]]
            covered = sorted(set(requested_languages) & set(languages))
            missing = sorted(set(requested_languages) - set(languages))
            selected.append({
                "profile_id": profile["id"], "name": profile["name"],
                "engine": profile["engine"], "languages": languages,
                "requested_languages_covered": covered,
                "missing_requested_languages": missing,
                "license_name": profile["license_name"],
                "license_url": profile["license_url"],
                "rendering_verified": False,
            })
    return {
        "schema_version": registry["schema_version"],
        "registry": str(Path(registry_path)),
        "requested_languages": list(requested_languages),
        "profiles": selected,
        "profile_count": len(profiles),
        "selection_is_user_controlled": True,
        "actual_singing_tested": False,
    }
