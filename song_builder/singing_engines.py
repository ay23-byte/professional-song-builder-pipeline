"""Evidence-based singing engine capability report.

This module intentionally distinguishes a renderer's published capabilities from
an engine that is installed, configured, and proven to sing the requested lyrics.
"""
from __future__ import annotations

from .brief import SongBrief


def _language_roots(brief: SongBrief | None) -> set[str]:
    if brief is None:
        return set()
    return {tag.lower().split("-")[0] for tag in brief.effective_languages}


def singing_engine_report(brief: SongBrief | None = None) -> dict:
    """Describe candidate engines without claiming that any is installed or ready."""
    languages = sorted(_language_roots(brief))
    is_hindi_request = bool({"hi"} & set(languages))
    is_english_request = bool({"en"} & set(languages))

    engines = [
        {
            "id": "openutau-diffsinger",
            "engine": "DiffSinger through OpenUtau",
            "availability": "free open-source ecosystem; user installs OpenUtau, engine and voicebank",
            "render_mode": "desktop GUI render; no official headless CLI is assumed",
            "hardware": "OpenUtau documents CPU rendering by default; DirectML is optional for supported discrete GPUs",
            "language_support": "voicebank-and-phonemizer-dependent",
            "requested_language_fit": (
                "unverified-for-Hindi-Hinglish" if is_hindi_request else
                "requires-a-voicebank-for-each-requested-language" if brief else
                "depends-on-installed-voicebank"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "A compatible DiffSinger voicebank and phonemizer must be installed separately.",
                "The OpenUtau export bridge creates a score, but the documented workflow renders through the desktop application.",
                "Hindi/Hinglish voicebank and phonemizer support has not been verified.",
                "No actual WAV has been generated and auditioned by this repository's CI.",
            ],
            "source": "https://github.com/openutau/OpenUtau/wiki/DiffSinger-support",
        },
        {
            "id": "soulx-singer",
            "engine": "SoulX-Singer",
            "availability": "open-source model weights and inference code",
            "render_mode": "Python inference with prepared prompt audio and aligned score metadata",
            "hardware": "official example defaults to CUDA; Intel Iris Xe CPU feasibility is not established",
            "language_support": ["Mandarin", "English", "Cantonese"],
            "requested_language_fit": (
                "unsupported-Hindi-Hinglish" if is_hindi_request else
                "partial-language-coverage" if brief and languages and not set(languages).issubset({"en", "zh", "yue"}) else
                "published-language-coverage" if brief else "Mandarin-English-Cantonese"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "Official examples require prepared prompt audio and aligned metadata rather than a simple project-native lyrics-plus-MIDI command.",
                "CUDA is the documented default; CPU support and performance on Intel Iris Xe are unverified.",
                "Hindi/Hinglish is not among the documented training languages.",
                "Actual generated audio has not been tested in this repository.",
            ],
            "source": "https://github.com/Soul-AILab/SoulX-Singer",
        },
        {
            "id": "vocalrender",
            "engine": "VocalRender",
            "availability": "Apache-2.0 released checkpoints and inference code",
            "render_mode": "score-native lyrics/word + MIDI pitch/note duration + tempo + singing reference audio",
            "hardware": "official demo requires a CUDA-capable GPU; each checkpoint is about 9.5 GB",
            "language_support": ["primarily Mandarin Chinese"],
            "requested_language_fit": (
                "unsupported-Hindi-Hinglish" if is_hindi_request else
                "not-verified-for-requested-language" if brief and is_english_request else
                "Mandarin-focused"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "Official demo requires CUDA and a clean 2–8 second singing reference clip.",
                "Each released checkpoint is approximately 9.5 GB.",
                "Released checkpoints primarily target Mandarin singing.",
                "No evidence supports running this model on Intel Iris Xe with 16 GB RAM.",
                "Actual generated audio has not been tested in this repository.",
            ],
            "source": "https://github.com/pymaster17/VocalRender",
        },
    ]

    return {
        "requested_languages": languages,
        "hardware_profile": "not auto-detected; assess on the target machine",
        "automatic_singing_ready": False,
        "actual_audio_tested": False,
        "engines": engines,
        "recommendation": (
            "Use OpenUtau + a verified DiffSinger voicebank as the most plausible CPU-capable "
            "local path, but keep vocal rendering manual until a compatible voicebank and "
            "headless renderer have passed an actual WAV audition. No candidate is currently "
            "verified for automatic Hindi/Hinglish singing on Intel Iris Xe."
        ),
    }
