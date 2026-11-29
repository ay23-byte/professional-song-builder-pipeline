# Professional Song Builder Pipeline

An open-source, zero-paid-API-first pipeline for creating original songs and instrumentals.

> Current status: the brief/validation foundation and a CPU-based synthesized instrumental
> preview engine are implemented. Real singing synthesis, recorded/SoundFont instruments,
> and commercial-grade mastering are not yet implemented.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m song_builder.cli doctor
python -m song_builder.cli build --brief examples/song_brief.json --output output/demo
```

The build creates a multi-track MIDI arrangement, arrangement JSON, stereo 44.1 kHz WAV,
production metadata and (when FFmpeg is installed) an MP3. The audio is an original CPU-
synthesized preview, not a SoundFont/recorded-instrument production. See
`docs/INSTRUMENTAL_RENDERING.md` for its quality boundaries.

Vocal and `both` jobs fail explicitly until real singing synthesis is available. No narration
TTS is passed off as singing. No paid API or model download is required.

## Rights

Project code is MIT licensed. Any optional future SoundFonts, models, datasets, samples and
third-party assets retain their own licenses. Verify rights before commercial use or publication.
