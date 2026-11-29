"""Free public-chart research and AI comparison for original songwriting.

The public Apple Music RSS feed supplies chart metadata, not audio or song lyrics.
AI analysis must state evidence limits and never reproduce reference material.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .api_resilience import call_with_auto_fallback, open_url_with_retry
from .brief import SongBrief

CHART_URL = "https://rss.applemarketingtools.com/api/v2/{country}/music/most-played/{limit}/songs.json"
DEFAULT_MODELS = {"gemini": "gemini-3.8-flash", "groq": "openai/gpt-oss-20b"}
COUNTRIES = {"in", "us", "gb", "ca", "au", "jp", "kr", "de", "fr", "br", "mx"}


def fetch_chart(country: str = "in", limit: int = 25, timeout: int = 30) -> list[dict]:
    """Fetch current chart metadata from Apple's public RSS endpoint."""
    country = country.lower().strip()
    if country not in COUNTRIES:
        raise ValueError(f"unsupported chart country {country!r}; choose from {sorted(COUNTRIES)}")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    if timeout < 1:
        raise ValueError("timeout must be positive")
    url = CHART_URL.format(country=country, limit=limit)
    request = urllib.request.Request(url, headers={"User-Agent": "SongBuilder/0.1"})
    try:
        with open_url_with_retry(request, timeout, "Apple Music", "chart") as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Apple Music chart returned HTTP {error.code}") from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"could not reach Apple Music chart: {error.reason}") from None
    except (TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"chart request failed: {error}") from error
    try:
        results = payload["feed"]["results"]
    except (KeyError, TypeError):
        raise RuntimeError("Apple Music chart response has an unexpected format") from None
    tracks = []
    for rank, item in enumerate(results, start=1):
        if not isinstance(item, dict) or not item.get("name") or not item.get("artistName"):
            continue
        tracks.append({
            "rank": rank,
            "title": str(item["name"]),
            "artist": str(item["artistName"]),
            "album": str(item.get("albumName", "")),
            "release_date": str(item.get("releaseDate", "")),
            "genres": [str(g["name"]) for g in item.get("genres", []) if isinstance(g, dict) and g.get("name")],
            "apple_music_url": str(item.get("url", "")),
            "source": "Apple Music public RSS chart",
        })
    if not tracks:
        raise RuntimeError("Apple Music returned no usable chart entries")
    return tracks


def _analysis_prompt(brief: SongBrief, tracks: list[dict], reference_notes: str = "") -> str:
    evidence = json.dumps(tracks, ensure_ascii=False, indent=2)
    chart_context = (
        "A current public chart snapshot was retrieved. Analyze only the supplied metadata."
        if tracks else
        "The public chart endpoint was unavailable. Do not invent current trends or pretend a chart was analyzed. "
        "Give brief-led creative recommendations only and clearly state that current trend evidence is unavailable."
    )
    return f"""You are a music-market research analyst and original-song creative director.
{chart_context}
Analyze the available evidence to inform a NEW original song.
SONG BRIEF:
{json.dumps({
    "title": brief.title, "theme": brief.theme, "genre": brief.genre,
    "mood": brief.mood, "languages": list(brief.effective_languages),
    "duration_seconds": brief.duration_seconds, "bpm": brief.bpm,
    "vocal_style": brief.vocal_style,
}, ensure_ascii=False)}
CURRENT CHART METADATA (rank, title, artist, album, release date, genres; NOT audio or lyrics):
{evidence}
OPTIONAL USER-SUPPLIED REFERENCE NOTES:
{reference_notes[:12000] if reference_notes else "None supplied."}

Return ONLY a JSON object with exactly these keys:
{{
 "trend_summary": "concise summary",
 "common_patterns": ["evidence-based patterns visible in the supplied metadata"],
 "lyric_storytelling_patterns": ["only observations supported by user notes; otherwise say insufficient lyric evidence"],
 "arrangement_patterns": ["only cautious genre-level hypotheses, clearly labelled as hypotheses"],
 "recommended_direction": ["specific original creative choices for this brief"],
 "originality_guardrails": ["ways to avoid copying references"],
 "confidence_limitations": ["what this metadata cannot establish"]
}}
Rules:
- Do not invent listening observations, lyrics, hooks, chord progressions, BPM, instrumentation, vocal tone, or song structures.
- The chart data alone does not contain audio or lyrics. If no user notes describe lyrical content, explicitly say lyric/script comparison is limited and recommend gathering licensed/user-provided notes.
- Never quote, reproduce, translate, paraphrase closely, or imitate any reference song's lyrics or distinctive melody.
- Do not imitate a named artist or singer. Extract broad, non-exclusive genre conventions only.
- Separate observed facts from hypotheses. Mention that chart ranking is a snapshot, not proof of enduring popularity.
- Make recommendations original and appropriate to the brief's requested languages and mood.
"""


def _request_analysis(provider: str, model: str | None, prompt: str, timeout: int) -> str:
    selected_model = model or DEFAULT_MODELS[provider]
    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{selected_model}:generateContent"
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35, "maxOutputTokens": 3500}}
        headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    else:
        url = "https://api.groq.com/openai/v1/chat/completions"
        body = {"model": selected_model,
                "messages": [{"role": "system", "content": "Return valid JSON only."},
                             {"role": "user", "content": prompt}],
                "temperature": 0.35, "max_tokens": 3500,
                "response_format": {"type": "json_object"}}
        headers = {"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json", "User-Agent": "SongBuilder/0.1"},
        method="POST",
    )
    try:
        with open_url_with_retry(request, timeout, provider, "analysis") as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:800]
        raise RuntimeError(f"{provider} analysis API returned HTTP {error.code}: {detail}") from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"could not reach {provider}: {error.reason}") from None
    except (TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"{provider} analysis request failed: {error}") from error
    try:
        if provider == "gemini":
            return "\n".join(p["text"] for p in result["candidates"][0]["content"]["parts"] if "text" in p)
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"{provider} returned an empty or unexpected analysis") from None


def _parse_analysis(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        result = json.loads(text)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"AI returned invalid research JSON: {error}") from error
    required = {
        "trend_summary", "common_patterns", "lyric_storytelling_patterns",
        "arrangement_patterns", "recommended_direction", "originality_guardrails",
        "confidence_limitations",
    }
    if not isinstance(result, dict) or set(result) != required:
        raise ValueError("AI research response does not match the required report schema")
    for key in required:
        value = result[key]
        if key == "trend_summary":
            if not isinstance(value, str) or not value.strip():
                raise ValueError("trend_summary must be non-empty text")
        elif not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise ValueError(f"{key} must be a list of strings")
    return result


def analyze_music_trends(
    brief: SongBrief,
    output: str | Path,
    country: str = "in",
    limit: int = 25,
    provider: str = "auto",
    model: str | None = None,
    reference_notes: str = "",
    timeout: int = 90,
) -> dict:
    """Fetch a public chart, compare metadata with AI, and save an auditable report."""
    brief.validate()
    auto_requested = provider == "auto"
    if provider == "auto":
        provider = "gemini" if os.getenv("GEMINI_API_KEY") else "groq" if os.getenv("GROQ_API_KEY") else ""
    if provider not in {"gemini", "groq"}:
        raise ValueError("Set GEMINI_API_KEY or GROQ_API_KEY, or select provider=gemini/groq")
    if timeout < 1:
        raise ValueError("timeout must be positive")
    chart_error = None
    try:
        tracks = fetch_chart(country, limit, min(timeout, 30))
    except RuntimeError as error:
        # Chart providers are optional research inputs, not a hard dependency for
        # creating an original song. Preserve the failure transparently and let
        # the AI continue from the user's brief without claiming trend evidence.
        tracks = []
        chart_error = str(error)
    initial_provider = provider
    prompt = _analysis_prompt(brief, tracks, reference_notes)

    def request_analysis(candidate: str) -> str:
        candidate_model = (
            model if candidate == initial_provider and model else DEFAULT_MODELS[candidate]
        )
        return _request_analysis(candidate, candidate_model, prompt, timeout)

    provider, content = call_with_auto_fallback(initial_provider, auto_requested, request_analysis)
    selected_model = (
        model if provider == initial_provider and model else DEFAULT_MODELS[provider]
    )
    analysis = _parse_analysis(content)
    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Apple Music public RSS chart" if tracks else None,
        "chart_status": "available" if tracks else "unavailable_fallback",
        "chart_error": chart_error,
        "country": country.lower(),
        "chart_limit": limit,
        "tracks": tracks,
        "provider": provider,
        "model": selected_model,
        "song_brief": {
            "title": brief.title, "theme": brief.theme, "genre": brief.genre,
            "mood": brief.mood, "languages": list(brief.effective_languages),
        },
        "analysis": analysis,
        "evidence_boundary": (
            "Chart metadata only; no audio or copyrighted lyrics were fetched. "
            "Lyric/script and sound-level comparisons require user-supplied notes or licensed evidence."
        ),
        "ready_for_songwriting": True,
    }
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report["output_file"] = str(path)
    return report
