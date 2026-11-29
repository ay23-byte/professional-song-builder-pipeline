# Professional Song Builder Pipeline

An open-source, zero-paid-API-first pipeline for creating original songs, instrumentals, vocal demos, mastered audio, visualizers, and YouTube-ready video packages.

> Status: initial project bootstrap. The pipeline is designed to run on GitHub Actions CPU runners and local Windows/Linux machines. Heavy generative models are optional adapters; the core workflow must remain testable without model downloads or external paid services.

## Goals

- Generate original song briefs and structured lyrics.
- Compose reproducible MIDI arrangements and render them with SoundFonts when available.
- Support optional local music-generation and vocal-generation backends without making them mandatory.
- Mix, master, validate, and package WAV/MP3/MP4 deliverables.
- Create lyric/visualizer videos and metadata for YouTube.
- Upload privately only when explicitly enabled and credentials are configured.
- Never silently substitute copyrighted recordings or unlicensed assets.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m song_builder.cli doctor
python -m song_builder.cli build --brief examples/song_brief.json --output output/demo
```

The default CPU-safe demo builds a structured song package and MIDI arrangement. Audio rendering requires a compatible MIDI synthesizer and SoundFont; optional generative backends can be configured separately.

## Configuration

See `docs/ARCHITECTURE.md`, `docs/CONFIGURATION.md`, and `.env.example`. Secrets belong in GitHub Actions secrets, never in source files.

## License

MIT for the project code. Generated content, model weights, SoundFonts, samples, and third-party assets remain subject to their own licenses. Check rights before publishing.
