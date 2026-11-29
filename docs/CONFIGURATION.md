# Configuration

The default build is offline and requires no API key. NumPy is installed as a runtime dependency for stereo CPU rendering.

- Install tests with pip install -e '.[dev]'.
- Install optional audio integrations with pip install -e '.[audio]'.
- Install FFmpeg separately for MP3 conversion.
- Provide a properly licensed SoundFont for realistic MIDI rendering; none is bundled.
- Store OAuth credentials in GitHub Actions secrets, never committed files.
- YouTube privacy must default to private. Public publishing requires a separate explicit setting.
- Check model, dataset, sample, SoundFont and asset licenses before commercial use or publication.

## Local AI lyrics

For local generation, install and run Ollama separately. For cloud generation,
set `GEMINI_API_KEY` or `GROQ_API_KEY` as environment variables or GitHub Actions
Secrets. Select `--provider local|gemini|groq`, or use `auto` (Gemini first, Groq
second, local Ollama last). Automatic selection does not retry after provider errors.
Free-tier quotas and eligible models are controlled by each provider.
