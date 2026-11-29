# Professional Song Builder Pipeline

An open-source, zero-paid-API-first pipeline for creating original songs and instrumentals.

> Current status: full-length synthesized instrumental previews, editable MIDI arrangements,
> song briefs and an OpenUtau vocal-score export bridge are implemented. Automatic singing WAV
> synthesis and commercial-grade mastering are not yet implemented.

## Quick start

~~~bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m song_builder.cli doctor
python -m song_builder.cli build --brief examples/song_brief.json --output output/demo
~~~

For a vocal score, install OpenUtau and a licensed voicebank, then export a project:

~~~bash
song-builder export-openutau --brief examples/vocal_brief.json --output output/vocal.ustx --singer-id "YOUR_SINGER_ID" --phonemizer "YOUR_PHONEMIZER"
~~~

Open the project in OpenUtau and render WAV from its GUI. The exporter does not claim that an
unrendered project is a vocal track. See docs/OPENUTAU_SINGING_BRIDGE.md for setup, language
constraints and licensing notes.

The built-in instrumental audio is an original CPU-synthesized preview, not a recording of real
instruments or a SoundFont production. See docs/INSTRUMENTAL_RENDERING.md.

No paid API or model download is required. Third-party voicebanks and models are not bundled;
check their individual licenses and terms before commercial use.
