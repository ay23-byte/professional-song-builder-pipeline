"""Free-tier API lyric generation using Gemini or Groq.

Only generates text lyrics. It does not compose music or synthesize singing.
"""
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "groq": "llama-3.3-70b-versatile",
}


def select_provider(provider="auto"):
    if provider not in {"auto", "gemini", "groq"}:
        raise ValueError("provider must be auto, gemini, or groq")
    if provider == "auto":
        if os.getenv("GEMINI_API_KEY"):
            return "gemini"
        if os.getenv("GROQ_API_KEY"):
            return "groq"
        raise ValueError("No AI key found. Set GEMINI_API_KEY or GROQ_API_KEY.")
    key_name = "GEMINI_API_KEY" if provider == "gemini" else "GROQ_API_KEY"
    if not os.getenv(key_name):
        raise ValueError(f"{key_name} is required when provider={provider}.")
    return provider


def build_lyric_prompt(brief):
    languages = ", ".join(brief.effective_languages)
    return (
        "You are a professional songwriter. Write original, singable song lyrics. "
        "Do not imitate or name any living artist. Return only lyrics with clear section "
        "labels such as [Intro], [Verse 1], [Pre-Chorus], [Chorus], [Verse 2], [Bridge], "
        "and [Outro]. Include a memorable, repeatable chorus, natural phrasing, coherent "
        "imagery, and a clear emotional progression. Avoid filler and awkward literal "
        "translations. For code-switching, switch naturally between the requested languages "
        "and prefix language changes with {hi}, {en}, or {hi-Latn} markers where applicable. "
        "Use Devanagari for Hindi unless the brief requests Latin-script Hindi. "
        f"Song title: {brief.title}. Theme/story: {brief.theme}. "
        f"Genre: {brief.genre}. Mood: {brief.mood}. Languages: {languages}. "
        f"Target duration: {brief.duration_seconds} seconds. Tempo: {brief.bpm} BPM. "
        f"Vocal style: {brief.vocal_style}. Song type: {brief.song_type}. "
        "Write enough material for the target duration, with a concise instrumental intro/outro "
        "indicated as section labels rather than sung stage directions."
    )


def _post_json(url, payload, headers, timeout):
    request = Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(f"AI provider returned HTTP {exc.code}: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Could not reach AI provider: {exc.reason}") from None
    except TimeoutError:
        raise RuntimeError("AI provider request timed out.") from None


def _extract_text(provider, data):
    try:
        if provider == "gemini":
            parts = data["candidates"][0]["content"]["parts"]
            text = "\n".join(part["text"] for part in parts if "text" in part)
        else:
            text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"{provider} returned an empty or unexpected response.") from None
    text = text.strip()
    if not text:
        raise RuntimeError(f"{provider} returned empty lyrics.")
    text = re.sub(r"^\x60{3}(?:text|markdown)?\s*|\s*\x60{3}$", "", text, flags=re.I).strip()
    if len(text) < 40:
        raise RuntimeError("Generated lyrics are too short; refusing to save an incomplete draft.")
    return text


def generate_lyrics(brief, provider="auto", model=None, timeout=90):
    """Generate lyrics using a configured provider and return text plus safe metadata."""
    if timeout < 1:
        raise ValueError("timeout must be positive")
    selected = select_provider(provider)
    model_name = model or DEFAULT_MODELS[selected]
    prompt = build_lyric_prompt(brief)
    if selected == "gemini":
        key = os.environ["GEMINI_API_KEY"]
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent"
        )
        data = _post_json(
            url,
            {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
             "generationConfig": {"temperature": 0.85, "maxOutputTokens": 4096}},
            {"x-goog-api-key": key},
            timeout,
        )
    else:
        key = os.environ["GROQ_API_KEY"]
        data = _post_json(
            "https://api.groq.com/openai/v1/chat/completions",
            {"model": model_name,
             "messages": [{"role": "system", "content": "You are a skilled original songwriter."},
                          {"role": "user", "content": prompt}],
             "temperature": 0.85, "max_tokens": 4096},
            {"Authorization": f"Bearer {key}"},
            timeout,
        )
    lyrics = _extract_text(selected, data)
    return {
        "lyrics": lyrics,
        "provider": selected,
        "model": model_name,
        "language_tags": list(brief.effective_languages),
        "actual_singing_generated": False,
        "note": "This is a lyric draft only; a separate singing engine must render real vocals.",
    }


def save_lyrics(result, output):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(result["lyrics"].rstrip() + "\n", encoding="utf-8")
    return str(path)
