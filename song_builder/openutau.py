"""OpenUtau USTX export with separate tracks for code-switched vocal languages.

Each OpenUtau track has one singer and one phonemizer. Mixed-language songs are
therefore split into sparse language-specific tracks rather than pretending one
phonemizer can pronounce every language.
"""
from pathlib import Path

from ruamel.yaml import YAML

from .brief import SongBrief
from .composition import make_arrangement, meter_quarter_beats
from .lyrics import parse_lyric_entries

TICKS_PER_BEAT = 480
USTX_VERSION = "0.9"


def _validate_language_renderers(languages, singer_id, phonemizer, language_singers, language_phonemizers):
    singer_map = dict(language_singers or {})
    phonemizer_map = dict(language_phonemizers or {})
    if len(languages) == 1:
        language = languages[0]
        singer_map.setdefault(language, singer_id)
        phonemizer_map.setdefault(language, phonemizer)
    missing_singers = [language for language in languages if not singer_map.get(language)]
    missing_phonemizers = [language for language in languages if not phonemizer_map.get(language)]
    if missing_singers or missing_phonemizers:
        details = []
        if missing_singers:
            details.append("singer IDs for " + ", ".join(missing_singers))
        if missing_phonemizers:
            details.append("phonemizers for " + ", ".join(missing_phonemizers))
        raise ValueError(
            "multilingual OpenUtau export requires explicit " + " and ".join(details)
            + "; provide --language-singer LANG=ID and --language-phonemizer LANG=NAME "
            "for every language tag in the lyrics."
        )
    for language in languages:
        if not isinstance(singer_map[language], str) or not singer_map[language].strip():
            raise ValueError(f"invalid singer_id for language {language!r}")
        if not isinstance(phonemizer_map[language], str) or not phonemizer_map[language].strip():
            raise ValueError(f"invalid phonemizer for language {language!r}")
    return singer_map, phonemizer_map


def make_ustx_project(
    brief: SongBrief,
    singer_id: str | None = None,
    phonemizer: str | None = None,
    language_singers=None,
    language_phonemizers=None,
):
    """Create a USTX project, splitting mixed-language lyrics into vocal tracks."""
    brief.validate()
    if brief.song_type not in {"vocal", "both"}:
        raise ValueError("OpenUtau export requires song_type='vocal' or 'both'.")
    if not brief.lyrics.strip():
        raise ValueError("Real singing requires supplied lyrics; no narration or placeholder lyrics are generated.")

    parsed = parse_lyric_entries(brief.lyrics, brief.lyric_alignment, brief.effective_languages)
    entries = parsed["entries"]
    if not entries:
        raise ValueError("No lyric entries found after removing section labels.")

    arrangement = make_arrangement(brief)
    melody = arrangement["tracks"]["lead"]
    if len(entries) > len(melody):
        raise ValueError(
            f"Brief contains {len(entries)} lyric entries but the score has {len(melody)} melody notes. "
            "Shorten lyrics or increase duration/tempo density before exporting."
        )

    # Preserve the existing sustain-fill behavior and language of the final entry.
    aligned = list(entries)
    while len(aligned) < len(melody):
        aligned.append({
            "text": "+",
            "language": aligned[-1]["language"],
            "script": "Common",
            "explicit_language": True,
        })

    languages = list(dict.fromkeys(entry["language"] for entry in aligned))
    singer_map, phonemizer_map = _validate_language_renderers(
        languages, singer_id, phonemizer, language_singers, language_phonemizers
    )

    tracks = []
    voice_parts = []
    for language in languages:
        track_no = len(tracks)
        language_notes = []
        for event, entry in zip(melody, aligned):
            if entry["language"] != language:
                continue
            language_notes.append({
                "position": round(event["beat"] * TICKS_PER_BEAT),
                "duration": max(60, round(event["duration_beats"] * TICKS_PER_BEAT)),
                "tone": max(0, min(127, event["note"])),
                "lyric": entry["text"],
                "pitch": {"data": [], "snap_first": True},
                "vibrato": {
                    "length": 0, "period": 175, "depth": 0,
                    "in": 10, "out": 10, "shift": 0, "drift": 0, "vol_link": 0,
                },
                "phoneme_expressions": [],
                "phoneme_overrides": [],
            })
        tracks.append({
            "singer": singer_map[language].strip(),
            "phonemizer": phonemizer_map[language].strip(),
            "track_name": f"Lead Vocal ({language})",
            "track_color": "Blue",
            "mute": False,
            "solo": False,
            "volume": 0.0,
            "voice_color_names": [],
        })
        voice_parts.append({
            "name": f"Lead Vocal ({language})",
            "track_no": track_no,
            "position": 0,
            "duration": round(
                arrangement["bars"] * meter_quarter_beats(brief.time_signature) * TICKS_PER_BEAT
            ),
            "notes": language_notes,
            "curves": [],
        })

    beats_per_bar, beat_unit = (int(value) for value in brief.time_signature.split("/"))
    return {
        "name": brief.title,
        "ustx_version": USTX_VERSION,
        "resolution": TICKS_PER_BEAT,
        "key": 0,
        "time_signatures": [{
            "bar_position": 0, "beat_per_bar": beats_per_bar, "beat_unit": beat_unit,
        }],
        "tempos": [{"position": 0, "bpm": brief.bpm}],
        "tracks": tracks,
        "voice_parts": voice_parts,
        "wave_parts": [],
        "expressions": {},
    }


def export_ustx(
    brief: SongBrief,
    output,
    singer_id: str | None = None,
    phonemizer: str | None = None,
    language_singers=None,
    language_phonemizers=None,
):
    """Write a UTF-8 YAML 1.2 USTX project for OpenUtau."""
    project = make_ustx_project(
        brief, singer_id, phonemizer, language_singers, language_phonemizers
    )
    target = Path(output)
    if target.suffix.lower() != ".ustx":
        raise ValueError("OpenUtau output path must end in .ustx")
    target.parent.mkdir(parents=True, exist_ok=True)
    yaml = YAML(typ="rt")
    yaml.version = (1, 2)
    yaml.allow_unicode = True
    with target.open("w", encoding="utf-8", newline="\n") as stream:
        yaml.dump(project, stream)
    return {
        "project": str(target),
        "tracks": len(project["tracks"]),
        "languages": [track["track_name"].removeprefix("Lead Vocal (").removesuffix(")") for track in project["tracks"]],
        "lyrics_tokens": parse_lyric_entries(
            brief.lyrics, brief.lyric_alignment, brief.effective_languages
        )["entry_count"],
        "lyric_language_counts": parse_lyric_entries(
            brief.lyrics, brief.lyric_alignment, brief.effective_languages
        )["language_counts"],
        "lyric_alignment": brief.lyric_alignment,
        "production_status": "openutau_project_exported_not_rendered",
    }
