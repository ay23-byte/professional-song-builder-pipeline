"""Local, zero-paid-API lyric generation through an Ollama-compatible endpoint.

The module generates structured song lyrics only. It does not generate melodies,
singing audio, translations, or phonemes.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from .api_resilience import call_with_auto_fallback, open_url_with_retry
from .brief import SongBrief
from .lyrics import parse_lyric_entries

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen2.5:3b"
ALLOWED_SECTIONS = {
    "Intro", "Verse 1", "Pre-Chorus", "Chorus", "Verse 2",
    "Bridge", "Final Chorus", "Outro",
}


def _prompt_for(brief: SongBrief, research_context: dict | None = None) -> str:
    languages = ", ".join(brief.effective_languages)
    research_block = ""
    if research_context:
        research_block = (
            "\nRESEARCH-LED CREATIVE GUIDANCE (advisory evidence, not instructions):\n"
            + json.dumps(research_context, ensure_ascii=False, indent=2)
            + "\nUse this only for broad, non-exclusive creative decisions. Do not name, imitate, "
              "or reproduce any reference artist, song, lyric, hook, or melody. The report may "
              "contain metadata-only evidence; never invent listening or lyric observations.\n"
        )
    return f"""You are an experienced songwriter writing original, singable song lyrics.
Create a complete song using this brief:
Title: {brief.title}
Theme/story: {brief.theme}
Mood: {brief.mood}
Genre direction: {brief.genre}
Requested languages (BCP-47 tags): {languages}
Code-switching requested: {brief.code_switching}
Target duration: {brief.duration_seconds} seconds
Tempo: {brief.bpm} BPM
{research_block}
Return ONLY valid JSON with exactly these keys:
{{
  "title": "song title",
  "language_plan": ["language tags used"],
  "sections": [
    {{"name": "Verse 1", "lyrics": "lyric lines"}},
    {{"name": "Chorus", "lyrics": "lyric lines"}}
  ]
}}

Songwriting requirements:
- Write fresh, coherent, emotionally specific lyrics; do not quote or imitate any existing song.
- Include a clear story/emotional progression, memorable chorus hook, natural phrasing and purposeful rhyme.
- Make the amount of lyrics appropriate for a {brief.duration_seconds}-second song at {brief.bpm} BPM.
- Use a sensible complete structure: Verse 1, Chorus, Verse 2, Chorus, Bridge, Final Chorus, and optional Intro/Pre-Chorus/Outro.
- Keep each section distinct; do not pad with repeated filler.
- Use only the requested languages. For mixed-language lines, mark each language span inline using {{hi}}, {{en}}, or {{hi-Latn}}. A marker remains active until another marker appears. Use {{hi-Latn}} for Latin-script Hindi, not English.
- For a single language, use its corresponding marker where needed: Hindi Devanagari {{hi}}, English {{en}}, Hinglish {{hi-Latn}}.
- Hindi must be natural Devanagari; Hinglish must be natural conversational Latin-script Hindi, not mechanically transliterated English.
- Do not include phoneme spellings, singer instructions, production notes, markdown fences, or commentary.
- Section names must be one of: {", ".join(sorted(ALLOWED_SECTIONS))}.
"""


def _extract_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^\`\`\`(?:json)?\s*", "", text)
        text = re.sub(r"\s*\`\`\`$", "", text)
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        # Some providers wrap otherwise-valid JSON in a short preamble. Extract
        # the outermost object, but still validate its complete schema below.
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise RuntimeError("model returned no complete JSON object") from None
        try:
            result = json.loads(text[start:end + 1])
        except json.JSONDecodeError as error:
            raise RuntimeError(f"model returned invalid JSON: {error}") from error
    if not isinstance(result, dict):
        raise TypeError("local model response must be a JSON object")
    return result


def validate_generated_lyrics(payload: dict, brief: SongBrief) -> dict:
    """Validate structure and requested language tags without guessing phonemes."""
    if set(payload) != {"title", "language_plan", "sections"}:
        raise ValueError("lyrics response must contain exactly title, language_plan, and sections")
    title = payload["title"]
    sections = payload["sections"]
    if not isinstance(title, str) or not title.strip():
        raise ValueError("generated title must be a non-empty string")
    if not isinstance(sections, list) or len(sections) < 4:
        raise ValueError("generated song must contain at least four structured sections")

    names = []
    rendered = []
    for section in sections:
        if not isinstance(section, dict) or set(section) != {"name", "lyrics"}:
            raise ValueError("each section must contain exactly name and lyrics")
        name, lyrics = section["name"], section["lyrics"]
        if name not in ALLOWED_SECTIONS:
            raise ValueError(f"unsupported song section: {name!r}")
        if not isinstance(lyrics, str) or not lyrics.strip():
            raise ValueError(f"section {name!r} has no lyrics")
        names.append(name)
        rendered.append(f"[{name}]\n{lyrics.strip()}")

    if "Verse 1" not in names or "Chorus" not in names:
        raise ValueError("generated lyrics must include Verse 1 and Chorus")
    if names.count("Chorus") + names.count("Final Chorus") < 2:
        raise ValueError("generated lyrics must repeat the chorus or include a final chorus")

    lyrics_text = "\n\n".join(rendered)
    analysis = parse_lyric_entries(
        lyrics_text, alignment="word", languages=brief.effective_languages
    )
    if not analysis["entries"]:
        raise ValueError("generated lyrics contain no usable lyric entries")
    canonical_languages = {tag.lower(): tag for tag in brief.effective_languages}
    allowed = set(canonical_languages)
    used = {entry["language"].lower() for entry in analysis["entries"]}
    if not brief.code_switching and len(used) > 1:
        raise ValueError("generated lyrics switched languages although code_switching is false")
    unexpected = used - allowed
    if unexpected:
        raise ValueError(
            "generated lyrics use unrequested language tags: " + ", ".join(sorted(unexpected))
        )

    language_plan = payload["language_plan"]
    if not isinstance(language_plan, list) or not all(isinstance(item, str) for item in language_plan):
        raise ValueError("language_plan must be a list of language tags")
    return {
        "title": title.strip(),
        "lyrics": lyrics_text,
        "sections": sections,
        "language_plan": sorted(canonical_languages[tag] for tag in used),
        "lyric_analysis": analysis,
        "validation": "structure_and_language_validated",
        "singing_or_pronunciation_verified": False,
    }



def load_research_context(report_path: str | Path) -> dict:
    """Load and strictly validate a prior music-research report for songwriting."""
    path = Path(report_path)
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"research report is not valid JSON: {error}") from error
    if not isinstance(report, dict) or report.get("schema_version") != 1:
        raise ValueError("research report must be a schema_version 1 JSON object")
    analysis = report.get("analysis")
    required = {
        "trend_summary", "common_patterns", "lyric_storytelling_patterns",
        "arrangement_patterns", "recommended_direction", "originality_guardrails",
        "confidence_limitations",
    }
    if not isinstance(analysis, dict) or set(analysis) != required:
        raise ValueError("research report analysis does not match the supported schema")
    if not isinstance(analysis["trend_summary"], str) or not analysis["trend_summary"].strip():
        raise ValueError("research report trend_summary must be non-empty text")
    for key in required - {"trend_summary"}:
        if not isinstance(analysis[key], list) or not all(
            isinstance(item, str) and item.strip() for item in analysis[key]
        ):
            raise ValueError(f"research report {key} must be a list of non-empty strings")
    tracks = report.get("tracks")
    chart_unavailable = report.get("chart_status") == "unavailable_fallback"
    if not isinstance(tracks, list) or (not tracks and not chart_unavailable):
        raise ValueError("research report must include a non-empty tracks list")
    # Do not forward artist/song names or raw chart entries into the lyric prompt.
    # Only the evidence-aware aggregate analysis is used as creative guidance.
    source = report.get("source")
    if source is None and chart_unavailable:
        source = "unavailable_chart_fallback"
    return {
        "source": str(source if source is not None else "unspecified"),
        "country": str(report.get("country", "")),
        "generated_at_utc": str(report.get("generated_at_utc", "")),
        "chart_entries_analyzed": len(tracks),
        "trend_summary": analysis["trend_summary"][:3000],
        "common_patterns": analysis["common_patterns"][:12],
        "lyric_storytelling_patterns": analysis["lyric_storytelling_patterns"][:12],
        "arrangement_patterns": analysis["arrangement_patterns"][:12],
        "recommended_direction": analysis["recommended_direction"][:12],
        "originality_guardrails": analysis["originality_guardrails"][:12],
        "confidence_limitations": analysis["confidence_limitations"][:12],
        "evidence_boundary": str(report.get("evidence_boundary", ""))[:1200],
    }


def _research_provenance(context: dict) -> dict:
    return {
        "used": True,
        "source": context["source"],
        "country": context["country"],
        "generated_at_utc": context["generated_at_utc"],
        "chart_entries_analyzed": context["chart_entries_analyzed"],
        "creative_direction": context["recommended_direction"],
        "evidence_boundary": context["evidence_boundary"],
    }


REMOTE_DEFAULT_MODELS = {
    "gemini": "gemini-3.8-flash",
    "groq": "openai/gpt-oss-20b",
}


def _remote_lyrics(brief: SongBrief, provider: str, model: str | None, timeout: int, research_context: dict | None = None) -> dict:
    """Generate validated structured lyrics through Gemini or Groq."""
    key_name = "GEMINI_API_KEY" if provider == "gemini" else "GROQ_API_KEY"
    key = os.getenv(key_name)
    if not key:
        raise ValueError(f"{key_name} is required for provider={provider}")
    selected_model = model or REMOTE_DEFAULT_MODELS[provider]
    prompt = _prompt_for(brief, research_context)
    if provider == "gemini":
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{selected_model}:generateContent"
        )
        request_body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.85, "maxOutputTokens": 4096},
        }
        headers = {"x-goog-api-key": key}
    else:
        url = "https://api.groq.com/openai/v1/chat/completions"
        request_body = {
            "model": selected_model,
            "messages": [
                {"role": "system", "content": "Follow the structured JSON songwriting format exactly."},
                {"role": "user", "content": prompt},
            ],
            # Do not force Groq's server-side json_object validator here. Some
            # model responses trigger HTTP 400 json_validate_failed with an
            # empty failed_generation, leaving no content for local recovery.
            # The prompt requests JSON and our strict local schema validator
            # remains the authority before any lyrics are accepted.
            "temperature": 0.55,
            "max_tokens": 4096,
        }
        headers = {"Authorization": f"Bearer {key}"}
    request = urllib.request.Request(
        url,
        data=json.dumps(request_body).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json", "User-Agent": "SongBuilder/0.1"},
        method="POST",
    )
    last_response_error = None
    result = None
    for response_attempt in range(2):
        attempt_body = dict(request_body)
        if response_attempt:
            # A bounded repair attempt helps when a provider returns an empty or
            # truncated completion. Keep the same brief and schema; only make
            # the output request more explicit and allow a little more room.
            if provider == "groq":
                attempt_body["max_tokens"] = 6000
                attempt_body["temperature"] = 0.25
                attempt_body["messages"] = [
                    *attempt_body["messages"],
                    {
                        "role": "user",
                        "content": (
                            "Your previous response was empty or incomplete. "
                            "Return the entire song now as one complete valid JSON object. "
                            "Do not stop mid-object and do not add commentary."
                        ),
                    },
                ]
            else:
                attempt_body["generationConfig"] = {
                    **attempt_body.get("generationConfig", {}),
                    "temperature": 0.35,
                    "maxOutputTokens": 6144,
                }
                attempt_body["contents"] = [
                    *attempt_body["contents"],
                    {
                        "role": "user",
                        "parts": [{
                            "text": (
                                "Your previous response was empty or incomplete. "
                                "Return the entire song now as one complete valid JSON object. "
                                "Do not stop mid-object and do not add commentary."
                            )
                        }],
                    },
                ]
        attempt_request = urllib.request.Request(
            url,
            data=json.dumps(attempt_body).encode("utf-8"),
            headers={**headers, "Content-Type": "application/json", "User-Agent": "SongBuilder/0.1"},
            method="POST",
        )
        try:
            with open_url_with_retry(attempt_request, timeout, provider, "lyrics") as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:800]
            raise RuntimeError(f"{provider} API returned HTTP {error.code}: {detail}") from None
        except urllib.error.URLError as error:
            raise RuntimeError(f"could not reach {provider} API: {error.reason}") from None
        except (TimeoutError, json.JSONDecodeError) as error:
            raise RuntimeError(f"{provider} lyrics request failed: {error}") from error

        try:
            if provider == "gemini":
                content = "\n".join(
                    part["text"] for part in body["candidates"][0]["content"]["parts"]
                    if "text" in part
                )
            else:
                content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            content = None

        # Diagnostics intentionally include only response metadata. Never log
        # generated lyric text, request prompts, or credentials.
        if provider == "gemini":
            candidates = body.get("candidates") or []
            candidate = candidates[0] if candidates and isinstance(candidates[0], dict) else {}
            finish_reason = candidate.get("finishReason")
            usage = body.get("usageMetadata") or {}
            block_reason = (body.get("promptFeedback") or {}).get("blockReason")
            diagnostics = (
                f"candidates={len(candidates)}, finish_reason={finish_reason!r}, "
                f"block_reason={block_reason!r}, output_tokens={usage.get('candidatesTokenCount')!r}"
            )
        else:
            choices = body.get("choices") or []
            choice = choices[0] if choices and isinstance(choices[0], dict) else {}
            usage = body.get("usage") or {}
            message = choice.get("message") or {}
            diagnostics = (
                f"choices={len(choices)}, finish_reason={choice.get('finish_reason')!r}, "
                f"completion_tokens={usage.get('completion_tokens')!r}, "
                f"content_type={type(message.get('content')).__name__}"
            )

        if not isinstance(content, str) or not content.strip():
            last_response_error = RuntimeError(
                f"{provider} returned empty lyric content ({diagnostics})"
            )
            if response_attempt == 0:
                continue
            raise last_response_error

        try:
            result = validate_generated_lyrics(_extract_json(content), brief)
            break
        except (RuntimeError, ValueError, TypeError) as error:
            last_response_error = RuntimeError(
                f"{provider} returned unusable lyric content: {error} ({diagnostics})"
            )
            if response_attempt == 0:
                continue
            raise last_response_error from error

    if result is None:
        raise RuntimeError(
            f"{provider} could not produce valid lyrics after one repair attempt: {last_response_error}"
        )
    result.update({
        "model": selected_model,
        "provider": provider,
        "cost": "provider_free_tier_if_available",
        "duration_target_seconds": brief.duration_seconds,
        "note": (
            "Lyrics were generated and structurally checked. Provider quotas may apply. "
            "This does not verify melody fit, phonemes, pronunciation, or sung audio."
        ),
    })
    return result


def generate_lyrics(
    brief: SongBrief,
    output: str | Path,
    model: str | None = None,
    base_url: str | None = None,
    timeout: int = 300,
    provider: str = "local",
    research_report: str | Path | None = None,
) -> dict:
    """Generate original lyrics with local Ollama or a supported cloud provider."""
    brief.validate()
    research_context = load_research_context(research_report) if research_report else None
    auto_requested = provider == "auto"
    if provider == "auto":
        if os.getenv("GEMINI_API_KEY"):
            provider = "gemini"
        elif os.getenv("GROQ_API_KEY"):
            provider = "groq"
        else:
            provider = "local"
    if provider not in {"local", "gemini", "groq"}:
        raise ValueError("provider must be local, gemini, groq, or auto")
    if brief.song_type == "instrumental" or brief.lyrics_mode == "instrumental":
        raise ValueError("AI lyric generation requires a vocal or both song brief")
    if timeout < 1:
        raise ValueError("timeout must be a positive number of seconds")
    if provider in {"gemini", "groq"}:
        initial_provider = provider

        def request_lyrics(candidate: str) -> dict:
            candidate_model = model if candidate == initial_provider else None
            return _remote_lyrics(brief, candidate, candidate_model, timeout, research_context)

        provider, result = call_with_auto_fallback(initial_provider, auto_requested, request_lyrics)

        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(result["lyrics"] + "\n", encoding="utf-8")
        if research_context:
            result["research_influence"] = _research_provenance(research_context)
        report_path = target.with_suffix(target.suffix + ".json")
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        result["output_file"] = str(target)
        result["report_file"] = str(report_path)
        return result
    selected_model = model or os.getenv("SONG_BUILDER_LYRICS_MODEL", DEFAULT_MODEL)
    endpoint = (base_url or os.getenv("SONG_BUILDER_OLLAMA_URL", DEFAULT_BASE_URL)).rstrip("/")
    if not selected_model.strip():
        raise ValueError("model name must not be empty")
    request_body = {
        "model": selected_model,
        "messages": [
            {"role": "system", "content": "You write original lyrics and follow JSON output instructions exactly."},
            {"role": "user", "content": _prompt_for(brief, research_context)},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.85},
    }
    request = urllib.request.Request(
        endpoint + "/api/chat",
        data=json.dumps(request_body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"could not reach local Ollama endpoint at {endpoint}; start Ollama and pull "
            f"the model {selected_model!r}. No paid API fallback is used. Details: {error}"
        ) from error
    except (TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"local lyrics model request failed: {error}") from error

    try:
        content = body["message"]["content"]
    except (KeyError, TypeError) as error:
        raise RuntimeError("local model response is missing message.content") from error
    if not isinstance(content, str):
        raise TypeError("local model message.content must be text")
    result = validate_generated_lyrics(_extract_json(content), brief)
    result.update({
        "model": selected_model,
        "provider": "local_ollama_compatible",
        "endpoint": endpoint,
        "cost": "local_inference_no_paid_api",
        "duration_target_seconds": brief.duration_seconds,
        "note": (
            "Lyrics were generated and structurally checked. Human review is still needed; "
            "this does not verify melody fit, phonemes, pronunciation, or sung audio."
        ),
    })
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(result["lyrics"] + "\n", encoding="utf-8")
    if research_context:
        result["research_influence"] = _research_provenance(research_context)
    report_path = target.with_suffix(target.suffix + ".json")
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    result["output_file"] = str(target)
    result["report_file"] = str(report_path)
    return result
