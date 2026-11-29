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

Install and run Ollama separately. Song Builder connects only to the configured local
Ollama-compatible endpoint by default (`http://127.0.0.1:11434`). Configure
`SONG_BUILDER_OLLAMA_URL` and `SONG_BUILDER_LYRICS_MODEL` if needed. No paid API key
or automatic cloud fallback is used. Model weights are not bundled; review their
licenses and local memory requirements.
