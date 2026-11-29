# Architecture

The project separates a deterministic offline core from optional generative adapters.

1. Brief validation: genre, mood, key, tempo, duration, language and theme.
2. Lyrics: structured lyric input; future LLM adapters must be optional and vendor-neutral.
3. Composition: deterministic chord and melody events with MIDI export.
4. Rendering: CPU-safe WAV proof renderer. This is a pipeline smoke output, not professional instrument production.
5. Vocals: future adapter for licensed local singing models or user recordings. Speech TTS is not singing synthesis.
6. Mix/master: planned objective checks for clipping, true peak, loudness, silence and duration.
7. Video: planned lyric video, artwork and waveform visualizer renderers.
8. Publishing: private by default, explicit opt-in, credentials required.

Large music models are optional because GitHub CPU runners and 16 GB consumer systems cannot reliably run them. CI validates the real core without downloading model weights.
