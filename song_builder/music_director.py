"""AI music direction selection from a validated brief and research report.

The model selects broad, original production parameters. It never receives raw chart
track names or artist names; only the aggregate evidence-aware research context.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from .api_resilience import call_with_auto_fallback, open_url_with_retry
from .brief import GENRES, MOODS, SongBrief
from .lyrics_generation import load_research_context
from .music_research import DEFAULT_MODELS

KEYS = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"}
METERS = {"2/4", "3/4", "4/4", "6/8", "12/8"}
DIRECTION_KEYS = {
    "genre", "mood", "bpm", "key", "time_signature",
    "arrangement_concept", "creative_rationale",
}


def _prompt(brief: SongBrief, research: dict) -> str:
    brief_data = {
        "title": brief.title, "theme": brief.theme, "starting_genre": brief.genre,
        "starting_mood": brief.mood, "languages": list(brief.effective_languages),
        "code_switching": brief.code_switching, "duration_seconds": brief.duration_seconds,
        "starting_bpm": brief.bpm, "starting_key": brief.key,
        "starting_time_signature": brief.time_signature, "song_type": brief.song_type,
        "vocal_style": brief.vocal_style,
    }
    return f"""Act as an experienced independent music director. Select a cohesive,
original musical direction for this new song using the brief and research findings.

BRIEF (immutable requirements: title, theme, languages, code-switching, duration,
song_type and vocal_style):
{json.dumps(brief_data, ensure_ascii=False, indent=2)}

AGGREGATED MUSIC RESEARCH (metadata-level evidence; no raw track/artist names):
{json.dumps(research, ensure_ascii=False, indent=2)}

Return ONLY one JSON object with exactly:
{{
  "genre": "one supported genre",
  "mood": "one supported mood",
  "bpm": 100,
  "key": "C",
  "time_signature": "4/4",
  "arrangement_concept": ["broad section/texture choices"],
  "creative_rationale": "brief explanation tied to this song"
}}

Allowed genres: {", ".join(sorted(GENRES))}
Allowed moods: {", ".join(sorted(MOODS))}
Allowed keys: {", ".join(sorted(KEYS))}
Allowed meters: {", ".join(sorted(METERS))}
BPM must be an integer from 50 to 200.
Choose a cohesive direction appropriate to the theme and languages; the starting
genre/mood/tempo/key/meter are suggestions, not hard locks. Keep the duration,
language, title, story and song type unchanged. Do not imitate any named artist,
song, melody, lyrics, hook or distinctive arrangement. Research is advisory only:
do not claim that chart metadata proves sound, lyrics, instrumentation or tempo.
Do not invent listening observations. Prefer original combinations and practical
arrangement ideas; avoid overproduced or contradictory directions.
"""


def _call_provider(provider: str, model: str | None, prompt: str, timeout: int) -> str:
    if provider not in {"gemini", "groq"}:
        raise ValueError("provider must be auto, gemini, or groq")
    selected_model = model or DEFAULT_MODELS[provider]
    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI_API_KEY is required for provider=gemini")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{selected_model}:generateContent"
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1800}}
        headers = {"x-goog-api-key": key}
    else:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise ValueError("GROQ_API_KEY is required for provider=groq")
        url = "https://api.groq.com/openai/v1/chat/completions"
        body = {"model": selected_model, "messages": [
            {"role": "system", "content": "Return valid JSON only."},
            {"role": "user", "content": prompt}],
            "temperature": 0.35, "max_tokens": 1800,
            "response_format": {"type": "json_object"}}
        headers = {"Authorization": f"Bearer {key}"}
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json", "User-Agent": "SongBuilder/0.1"},
        method="POST",
    )
    try:
        with open_url_with_retry(request, timeout, provider, "music-director") as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"{provider} music-director API returned HTTP {error.code}: {detail}") from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"could not reach {provider}: {error.reason}") from error
    except (TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"{provider} music-director request failed: {error}") from error
    try:
        if provider == "gemini":
            return "\n".join(part["text"] for part in payload["candidates"][0]["content"]["parts"] if "text" in part)
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"{provider} returned an empty or unexpected music direction") from None


def validate_direction(payload: dict) -> dict:
    """Reject malformed or out-of-range direction; never silently repair AI output."""
    if not isinstance(payload, dict) or set(payload) != DIRECTION_KEYS:
        raise ValueError("music direction must contain exactly the seven required fields")
    if payload["genre"] not in GENRES:
        raise ValueError(f"unsupported music-director genre: {payload['genre']!r}")
    if payload["mood"] not in MOODS:
        raise ValueError(f"unsupported music-director mood: {payload['mood']!r}")
    if not isinstance(payload["bpm"], int) or isinstance(payload["bpm"], bool) or not 50 <= payload["bpm"] <= 200:
        raise ValueError("music-director bpm must be an integer from 50 to 200")
    if payload["key"] not in KEYS:
        raise ValueError("music-director key is unsupported")
    if payload["time_signature"] not in METERS:
        raise ValueError("music-director time_signature is unsupported")
    for field in ("arrangement_concept",):
        value = payload[field]
        if not isinstance(value, list) or not 2 <= len(value) <= 10 or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            raise ValueError(f"{field} must contain 2..10 non-empty strings")
    if not isinstance(payload["creative_rationale"], str) or not payload["creative_rationale"].strip():
        raise ValueError("creative_rationale must be non-empty text")
    return {
        "genre": payload["genre"], "mood": payload["mood"], "bpm": payload["bpm"],
        "key": payload["key"], "time_signature": payload["time_signature"],
        "arrangement_concept": [item.strip() for item in payload["arrangement_concept"]],
        "creative_rationale": payload["creative_rationale"].strip(),
    }


def direct_music_style(
    brief_path: str | Path, research_report: str | Path, output_dir: str | Path,
    provider: str = "auto", model: str | None = None, timeout: int = 90,
) -> dict:
    """Select a research-informed style and save an immutable directed brief."""
    if timeout < 1:
        raise ValueError("timeout must be positive")
    source = Path(brief_path)
    original_data = json.loads(source.read_text(encoding="utf-8"))
    brief = SongBrief.from_dict(original_data)
    research = load_research_context(research_report)
    auto_requested = provider == "auto"
    if provider == "auto":
        provider = "gemini" if os.getenv("GEMINI_API_KEY") else "groq" if os.getenv("GROQ_API_KEY") else ""
    if provider not in {"gemini", "groq"}:
        raise ValueError("Set GEMINI_API_KEY or GROQ_API_KEY, or choose provider=gemini/groq")
    initial_provider = provider
    prompt = _prompt(brief, research)

    def request_direction(candidate: str) -> str:
        candidate_model = (
            model if candidate == initial_provider and model else DEFAULT_MODELS[candidate]
        )
        return _call_provider(candidate, candidate_model, prompt, timeout)

    provider, content = call_with_auto_fallback(initial_provider, auto_requested, request_direction)
    selected_model = (
        model if provider == initial_provider and model else DEFAULT_MODELS[provider]
    )
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        direction = validate_direction(json.loads(cleaned))
    except json.JSONDecodeError as error:
        raise RuntimeError(f"AI returned invalid music-direction JSON: {error}") from error

    directed = dict(original_data)
    directed.update({key: direction[key] for key in ("genre", "mood", "bpm", "key", "time_signature")})
    SongBrief.from_dict(directed)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    direction_report = {
        "schema_version": 1, "provider": provider, "model": selected_model,
        "direction": direction,
        "research_provenance": {
            "source": research["source"], "country": research["country"],
            "generated_at_utc": research["generated_at_utc"],
            "chart_entries_analyzed": research["chart_entries_analyzed"],
            "evidence_boundary": research["evidence_boundary"],
        },
        "originality_guardrails": research["originality_guardrails"],
        "confidence_limitations": research["confidence_limitations"],
        "immutable_brief_fields": [
            "title", "theme", "languages", "language", "code_switching",
            "duration_seconds", "song_type", "vocal_style",
        ],
        "evidence_boundary": (
            "AI selected broad creative parameters from aggregate chart metadata and brief. "
            "No chart audio or lyrics were analyzed; this is not proof of commercial success."
        ),
    }
    direction_path = out / "song_direction.json"
    brief_path_out = out / "directed_brief.json"
    direction_path.write_text(json.dumps(direction_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    brief_path_out.write_text(json.dumps(directed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "provider": provider, "model": selected_model, "direction": direction,
        "direction_file": str(direction_path), "directed_brief_file": str(brief_path_out),
        "lyrics_generated": False, "singing_audio_generated": False,
        "next_step": "Use directed_brief.json for research-and-write or generate-lyrics, then compose and render with a real singing engine.",
    }
