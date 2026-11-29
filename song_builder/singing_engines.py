"""Evidence-based singing engine capability report."""
from __future__ import annotations

from .brief import SongBrief
from .hardware import detect_host_profile


def _language_roots(brief: SongBrief | None) -> set[str]:
    if brief is None:
        return set()
    return {tag.lower().split("-")[0] for tag in brief.effective_languages}


def singing_engine_report(brief: SongBrief | None = None, host_profile: dict | None = None) -> dict:
    """Describe candidates against the detected host without claiming readiness."""
    languages = sorted(_language_roots(brief))
    is_hindi_request = "hi" in languages
    is_english_request = "en" in languages
    host = host_profile if host_profile is not None else detect_host_profile()
    accelerators = host.get("accelerators", {})
    cuda_available = accelerators.get("cuda_available") is True
    version_parts = str(host.get("python_version", "0.0")).split(".")[:2]
    python_version = tuple(int(part) for part in version_parts if part.isdigit())
    is_python_312 = python_version >= (3, 12)

    engines = [
        {
            "id": "openutau-diffsinger",
            "engine": "DiffSinger through OpenUtau",
            "role": "score-conditioned singing voice synthesis",
            "availability": "free open-source ecosystem; user installs OpenUtau, engine and voicebank",
            "render_mode": "desktop GUI render; no official headless CLI is assumed",
            "hardware_requirement": "OpenUtau documents CPU rendering by default; DirectML acceleration is optional",
            "host_fit": "plausible-cpu-path-unverified",
            "language_support": "voicebank-and-phonemizer-dependent",
            "requested_language_fit": (
                "unverified-for-Hindi-Hinglish" if is_hindi_request else
                "requires-a-voicebank-for-each-requested-language" if brief else
                "depends-on-installed-voicebank"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "A compatible DiffSinger voicebank and phonemizer must be installed separately.",
                "The documented OpenUtau workflow renders through the desktop application.",
                "Hindi/Hinglish voicebank and phonemizer support has not been verified.",
                "This repository has not rendered and auditioned a real vocal with this engine.",
            ],
            "source": "https://github.com/openutau/OpenUtau/wiki/DiffSinger-support",
        },
        {
            "id": "soulx-singer",
            "engine": "SoulX-Singer",
            "role": "score-conditioned and melody-conditioned singing synthesis",
            "availability": "open-source inference code and model weights",
            "render_mode": "Python inference with prepared prompt audio and aligned score metadata",
            "hardware_requirement": "official example is CUDA-oriented; CPU performance is not established",
            "host_fit": "cuda-present-but-not-integration-tested" if cuda_available else "not-a-verified-fit-without-cuda",
            "language_support": ["Mandarin", "English", "Cantonese"],
            "requested_language_fit": (
                "unsupported-Hindi-Hinglish" if is_hindi_request else
                "partial-language-coverage" if brief and languages and not set(languages).issubset({"en", "zh", "yue"}) else
                "published-language-coverage" if brief else "Mandarin-English-Cantonese"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "Official examples require prepared prompt audio and aligned metadata rather than a simple project-native lyrics-plus-MIDI command.",
                "CUDA is the documented default; detected CUDA does not prove successful model execution.",
                "Hindi/Hinglish is not among the documented training languages.",
                "No generated audio has been tested and auditioned by this repository.",
            ],
            "source": "https://github.com/Soul-AILab/SoulX-Singer",
        },
        {
            "id": "vocalrender",
            "engine": "VocalRender",
            "role": "score-native singing voice synthesis",
            "availability": "released inference code and checkpoints; check each checkpoint's terms",
            "render_mode": "lyrics/syllables + MIDI pitch/note duration + tempo + singing reference audio",
            "hardware_requirement": "full generation requires a CUDA-capable compute node; checkpoints are about 9.5 GB each",
            "host_fit": "cuda-present-but-not-integration-tested" if cuda_available else "not-a-fit-without-cuda",
            "language_support": ["primarily Mandarin Chinese"],
            "requested_language_fit": (
                "unsupported-Hindi-Hinglish" if is_hindi_request else
                "not-verified-for-requested-language" if brief and is_english_request else
                "Mandarin-focused"
            ),
            "automatic_pipeline_ready": False,
            "blockers": [
                "Full inference requires CUDA and a clean 2-8 second singing reference clip.",
                "Each released checkpoint is approximately 9.5 GB.",
                "Hindi/Hinglish singing is not documented as supported.",
                "Detected CUDA does not prove sufficient VRAM or successful inference.",
                "No generated audio has been tested and auditioned by this repository.",
            ],
            "source": "https://github.com/pymaster17/VocalRender",
        },
        {
            "id": "yue2",
            "engine": "YuE2",
            "role": "full-song generation (not a deterministic standalone vocal-stem renderer)",
            "availability": "open-source code and model weights; verify model terms before use",
            "render_mode": "text/style/lyrics-to-complete-song generation",
            "hardware_requirement": "documented starting point: BF16-capable NVIDIA GPU with 24 GB VRAM and Python 3.12",
            "host_fit": "cuda-present-require-vram-and-bf16-verification" if cuda_available else "not-a-fit-without-cuda",
            "python_fit": "python-3.12-or-newer-required-by-current-generation-guide" if not is_python_312 else "python-version-compatible-only",
            "language_support": "not sufficiently enumerated in the reviewed guide; Hindi/Hinglish unverified",
            "requested_language_fit": "unverified-for-requested-languages",
            "automatic_pipeline_ready": False,
            "blockers": [
                "The documented starting point requires a BF16-capable NVIDIA GPU with 24 GB VRAM.",
                "This is a full-song generator, not a drop-in renderer for this project's separate vocal stem.",
                "The current YuE2 guide specifies Python 3.12; this project supports Python 3.10 and newer.",
                "No generated audio has been tested and auditioned by this repository.",
            ],
            "source": "https://github.com/multimodal-art-projection/YuE",
        },
    ]
    return {
        "requested_languages": languages,
        "hardware_profile": host,
        "automatic_singing_ready": False,
        "actual_audio_tested": False,
        "engines": engines,
        "recommendation": (
            "For a CPU-first Windows workflow, investigate OpenUtau + a licensed, "
            "language-compatible DiffSinger voicebank first. Keep vocal rendering manual "
            "until a real vocal WAV has been generated, checked, and auditioned. No candidate "
            "is currently verified for automatic Hindi/Hinglish singing."
        ),
        "verification_policy": (
            "Installed packages, detected accelerators, and non-silent WAV checks are not "
            "proof of sung content. Production readiness requires a real render from this "
            "project's lyrics and score plus human listening review."
        ),
    }
