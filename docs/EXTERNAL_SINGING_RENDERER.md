# External singing renderer protocol

The project does not bundle a singing model. This adapter lets a separately installed,
free or locally hosted singing engine render a real vocal WAV without coupling the
song builder to an unverified model-specific API.

## Command contract

Pass a command template to `song-builder build`. It must contain both
`{manifest}` and `{output}` placeholders. The adapter also supports
`{midi}`, `{lyrics}`, and `{arrangement}`.

~~~bash
song-builder build --brief examples/vocal_brief.json --output output/vocal-song \
  --singing-renderer "python tools/my_singing_renderer.py --manifest {manifest} --output {output}"
~~~

The renderer receives a JSON manifest with:
- `protocol_version`: currently 1
- `task`: `singing_voice_synthesis`
- `brief`: normalized song brief, including requested languages, style, tempo, key and lyrics
- `arrangement_json`, `midi_file`, and `lyrics_file`: absolute paths to the generated inputs
- `output_wav`: absolute destination for the generated vocal
- `audio_requirements`: required output format

The renderer must write an actual vocal performance to the requested output path and exit
with code 0. The adapter invokes the process without a shell, removes any stale output
before invocation, applies a configurable timeout, and captures error output.

## Audio acceptance checks

The adapter currently accepts only:
- WAV container, uncompressed signed 16-bit PCM
- 44,100 Hz sample rate
- Mono or stereo
- At least 0.5 seconds of audio
- Non-silent audio above conservative peak and RMS floors

A missing file, malformed WAV, unsupported format, silent output, nonzero process exit,
or timeout fails the build. These checks validate file format and signal level only;
they cannot determine whether non-silent audio is genuinely sung vocals rather than a tone,
speech, or noise. The selected renderer is responsible for producing singing, and the user
must listen to the vocal before release. The adapter never generates substitute narration,
tones, or instrumental audio itself. The original validated vocal is kept as
`vocal.wav`, then mixed with the instrumental and recorded in `metadata.json`. Metadata explicitly records
that singing content has not been machine-verified.

## Important model boundary

This protocol is an integration point, not a bundled AI singing model. A renderer must
genuinely support singing synthesis and the supplied score/lyrics inputs. It is responsible
for phoneme conversion, language support, singer/reference preparation, and model weights.
The adapter cannot make a model support Hindi/Hinglish if the model does not.

SoulX-Singer is a promising research candidate, but its currently documented workflow
uses prepared prompt audio and aligned prompt/target metadata, with inference defaulting
to CUDA. Its official examples do not yet provide a simple direct lyrics-plus-MIDI
renderer contract. Therefore this project does not label SoulX-Singer as an installed,
working backend or claim that it runs on CPU/Intel Iris Xe. See the
[official SoulX-Singer repository](https://github.com/Soul-AILab/SoulX-Singer).

## Timeout and diagnostics

The default timeout is 3,600 seconds. Increase or decrease it for the model and hardware:

~~~bash
song-builder build --brief examples/vocal_brief.json --output output/song \
  --singing-renderer "python renderer.py --manifest {manifest} --output {output}" \
  --renderer-timeout 7200
~~~

Run `song-builder doctor` to see that the external adapter is available. This reports
only the adapter, not whether a model, voicebank, reference recording, or GPU is installed.
