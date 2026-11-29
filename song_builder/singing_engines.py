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
        {
            "id": "tcsinger2",
            "engine": "TCSinger 2",
            "role": "multilingual zero-shot singing voice synthesis and style transfer",
            "availability": "open-source implementation; requires prepared trained checkpoint and auxiliary assets",
            "render_mode": "Python inference from processed manifest with phonemes, durations, F0, score and style metadata",
            "hardware_requirement": "official quick start specifies PyTorch 2.1.0 with CUDA 12.1",
            "host_fit": "not-a-verified-fit-without-cuda",
            "language_support": "multilingual research model; exact Hindi/Hinglish checkpoint coverage must be verified",
            "requested_language_fit": "unverified-for-Hindi-Hinglish",
            "automatic_pipeline_ready": False,
            "blockers": [
                "Requires trained checkpoint, matching configuration, VAE, encoders, vocoder and prepared manifest; quick start does not supply a ready general checkpoint.",
                "Official quick start specifies CUDA 12.1; no verified Intel Iris Xe or CPU path is documented.",
                "Example inference is limited to eligible items up to 20 seconds; full-song rendering requires segmentation and stitching.",
                "Hindi/Hinglish quality and exact language coverage have not been verified.",
                "No generated audio has been tested and auditioned by this project."
            ],
            "source": "https://github.com/AaronZ345/TCSinger2"
        },
        {
            "id": "yingmusic-singer-plus",
            "engine": "YingMusic-Singer-Plus",
            "role": "melody-guided singing voice editing and lyric replacement",
            "availability": "open-source code with online demo; model weights/runtime and demo capacity are separate constraints",
            "render_mode": "reference singing vocal + melody audio + replacement lyrics; 44.1 kHz stereo output",
            "hardware_requirement": "published prebuilt environments target NVIDIA GPU; local CPU/Iris Xe fit is not established",
            "host_fit": "not-a-verified-fit-without-cuda",
            "language_support": [
                "Chinese",
                "English"
            ],
            "requested_language_fit": "unsupported-Hindi-Hinglish",
            "automatic_pipeline_ready": False,
            "blockers": [
                "Requires an existing clean vocal melody reference, not just this project's MIDI and lyrics.",
                "Published language support is Chinese and English; Hindi/Hinglish is not documented.",
                "Published prebuilt environments target NVIDIA GPU; CPU/Iris Xe execution is not verified.",
                "Public demo is not a guaranteed free, quota-stable production API.",
                "No output has been generated and auditioned by this project."
            ],
            "source": "https://github.com/ASLP-lab/YingMusic-Singer-Plus"
        },
        {
            "id": "techsinger",
            "engine": "TechSinger",
            "role": "technique-controllable multilingual singing voice synthesis",
            "availability": "open-source research code and checkpoints; verify checkpoint availability and terms",
            "render_mode": "research inference with prepared singing data and model assets",
            "hardware_requirement": "project quick start expects NVIDIA GPU with CUDA and cuDNN",
            "host_fit": "not-a-fit-without-cuda",
            "language_support": "multilingual research model; exact Hindi/Hinglish coverage unverified",
            "requested_language_fit": "unverified-for-Hindi-Hinglish",
            "automatic_pipeline_ready": False,
            "blockers": [
                "Official quick start expects NVIDIA GPU, CUDA and cuDNN.",
                "A project-compatible inference adapter and verified released checkpoint are not available in this repository.",
                "Hindi/Hinglish phoneme inventory and pronunciation quality have not been verified.",
                "No generated audio has been tested and auditioned by this project."
            ],
            "source": "https://github.com/gwx314/TechSinger"
        },
        {
            "id": "freesvc",
            "engine": "FreeSVC",
            "role": "multilingual singing voice conversion (not text-to-singing synthesis)",
            "availability": "open-source research implementation",
            "render_mode": "converts an existing sung vocal recording to another voice; does not create performance from lyrics and MIDI alone",
            "hardware_requirement": "PyTorch inference stack; target-host performance and accelerator compatibility require a real test",
            "host_fit": "not-tested-on-current-host",
            "language_support": "multilingual singing voice conversion research; Hindi-specific quality not established",
            "requested_language_fit": "conversion-only-not-verified-for-Hindi",
            "automatic_pipeline_ready": False,
            "blockers": [
                "Requires an already-sung source vocal; it cannot replace the missing singing synthesis stage.",
                "Multilingual conversion claims do not prove Hindi/Hinglish synthesis or pronunciation.",
                "No compatible source-vocal workflow, model setup or audio has been tested by this project."
            ],
            "source": "https://github.com/freds0/free-svc"
        },
        {
            "id": "soulx-singer-svc",
            "engine": "SoulX-Singer-SVC",
            "role": "language-agnostic singing voice conversion (not text-to-singing synthesis)",
            "availability": "released open-source inference code and models",
            "render_mode": "converts an existing sung vocal recording while preserving melody, rhythm and lyric content",
            "hardware_requirement": "CUDA-oriented model family; host execution must be verified",
            "host_fit": "not-a-verified-fit-without-cuda",
            "language_support": "language-agnostic conversion is claimed; this is not evidence of Hindi text-to-singing generation",
            "requested_language_fit": "conversion-only-not-verified-for-Hindi-synthesis",
            "automatic_pipeline_ready": False,
            "blockers": [
                "Requires a source singing performance; cannot generate a vocal from lyrics and MIDI alone.",
                "Language-agnostic conversion does not establish Hindi/Hinglish phoneme generation or text-to-singing support.",
                "No project integration or real audio test has been completed."
            ],
            "source": "https://github.com/Soul-AILab/SoulX-Singer"
        }
    ]
    return {
        "requested_languages": languages,
        "hardware_profile": host,
        "automatic_singing_ready": False,
        "actual_audio_tested": False,
        "engines": engines,
        "excluded_speech_generators": [{"id": "voxcpm2", "name": "VoxCPM2", "reason": "multilingual speech TTS, including Hindi, but not a score-conditioned singing synthesizer", "source": "https://github.com/OpenBMB/VoxCPM"}],
        "recommendation": (
            "For a CPU-first Windows workflow, OpenUtau + a licensed, language-compatible "
            "DiffSinger voicebank remains the only documented CPU-first route in this review, "
            "but Hindi/Hinglish and headless automation are unverified. YingMusic-Singer-Plus "
            "is only a possible English manual experiment when a clean melody vocal reference "
            "exists; its public demo is not a guaranteed production API. TCSinger 2 and TechSinger "
            "are research/CUDA paths, while FreeSVC and SoulX-Singer-SVC only convert an existing "
            "sung vocal. No candidate is verified for automatic Hindi/Hinglish singing."
        ),
        "verification_policy": (
            "Installed packages, detected accelerators, and non-silent WAV checks are not "
            "proof of sung content. Production readiness requires a real render from this "
            "project's lyrics and score plus human listening review."
        ),
    }
