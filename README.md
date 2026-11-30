# Professional Song Builder Pipeline

An open-source, zero-paid-API-first pipeline for creating original songs and instrumentals.

> Current status: full-length synthesized instrumental previews, editable MIDI arrangements,
> AI-directed lyrics, and a remote HeartMuLa 3B full-song singing integration are implemented.
> HeartMuLa is the required singing engine; Kaggle and Lightning AI are optional GPU execution providers.
> Kaggle queue capacity and Lightning free-credit balances/GPU availability are not guaranteed. If no
> supported GPU provider is available, vocal builds preserve lyrics and arrangements and report the
> blocked singing stage rather than fabricating vocals. Optional two-pass FFmpeg loudness mastering
> is available when FFmpeg is installed.

## One-command song creation

The `create-song` command connects current chart research, AI music direction,
original multilingual lyrics, composition, and the configured singing path:

```powershell
song-builder create-song --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song --provider auto --singer-registry singer_profiles.json --singer-profile my-multilingual-singer --check-voicebank-paths
```

For vocal songs, this prepares a selected OpenUtau score bundle unless a real
external singing renderer is configured. It does not pretend that a prepared
score is a rendered vocal. With an external renderer, it validates the WAV
format, assembles the mix and master, and still requires listening review.
Instrumental briefs skip lyrics and create an instrumental package.

See [Unified song creation workflow](docs/UNIFIED_SONG_WORKFLOW.md) for all
completion states, provider behavior, and examples.

## Create songs from GitHub Actions (no local IDE)

Open **Actions → Create Original Song → Run workflow** on `main`, fill in the
song brief, choose Gemini/Groq, and run. The workflow performs research,
AI direction, lyric generation, composition, and the available render/preparation
steps on a GitHub-hosted runner. It uploads the generated files as the
`song-builder-output` artifact for 14 days.

Add `GEMINI_API_KEY` and/or `GROQ_API_KEY` in repository Actions secrets.
For vocal/both songs, HeartMuLa 3B is the required actual singing engine and
Kaggle and Lightning AI are optional GPU execution providers. Kaggle credentials
are not needed for instrumental builds or to prepare lyrics and arrangements.
Lightning can use its no-card starter credits after account setup, but those
credits are limited and not a recurring guaranteed GPU allowance. Without a
supported GPU provider, the workflow clearly reports that singing could not
run and never fabricates vocals. See
[GitHub Actions song creation](docs/GITHUB_ACTIONS_SONG_CREATION.md).

## Quick start

~~~bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m song_builder.cli doctor
python -m song_builder.cli build --brief examples/song_brief.json --output output/demo
~~~

## Lyric-to-melody alignment

Vocal builds with supplied lyrics now create `lyric_alignment.json`, mapping
estimated Hindi/English/Hinglish syllables to lead melody MIDI notes. You can
also run it separately:

```powershell
song-builder align-lyrics --brief output/new-song/directed_brief.json --lyrics output/new-song/lyrics.txt --arrangement output/new-song/arrangement.json --output output/new-song/lyric_alignment.json
```

This is a transparent heuristic mapping report, not a phonemizer or singing
renderer. It does not optimize word stress, natural prosody, melisma or change
the MIDI melody. Vocal builds also create `prosody_report.json` with conservative
stress-placement and phrase-ending diagnostics. These are review prompts, not
automatic corrections. See [Lyric-to-melody alignment](docs/LYRIC_MELODY_ALIGNMENT.md)
and [phrase-aware prosody diagnostics](docs/PHRASE_AWARE_PROSODY.md).

## Automatic AI music direction

The Music Director uses your Gemini/Groq key and an existing research report to
automatically choose genre, mood, BPM, key, meter and a cohesive arrangement concept.
It writes a reusable `song_direction.json` and a `directed_brief.json`; title,
theme, languages, code-switching, duration and song type remain unchanged.

```powershell
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/music_research_report.json
song-builder music-director --brief examples/hindi_hinglish_vocal_brief.json --research-report output/new-song/music_research_report.json --output output/new-song --provider auto
song-builder research-and-write --brief output/new-song/directed_brief.json --output output/new-song/lyrics.txt --research-output output/new-song/music_research_report.json --provider auto
```

The director sees aggregate research findings, not raw chart song/artist names. Chart
metadata does not prove what a song sounds like or what its lyrics say. It selects
broad original creative parameters and never imitates a named artist or song. It
does not itself generate vocals or a finished song. See
[AI Music Director](docs/AI_MUSIC_DIRECTOR.md).

## Local AI lyric generation

Generate original structured lyrics from a song idea using a locally running Ollama model.
This adds no paid API dependency and does not send prompts to a cloud provider:

```powershell
ollama pull qwen2.5:3b
ollama serve
song-builder generate-lyrics --brief examples/ai_lyrics_brief.json --output output/new-song/lyrics.txt
```

The integrated command first fetches the current India Apple Music public chart, asks Gemini/Groq
for an evidence-aware trend report, then passes only the validated high-level creative direction
into the lyric-writing prompt. It writes `lyrics.txt`, `lyrics.txt.json`, and
`music_research_report.json`. It supports Hindi, English and Hinglish language markers.
Use `generate-lyrics --research-report output/new-song/music_research_report.json` to reuse a
previous report without fetching the chart again. This stage creates lyrics only: it does not
compose a melody, generate phonemes, synthesize singing, or verify pronunciation. See
[research-led songwriting](docs/RESEARCH_DRIVEN_SONGWRITING.md).

## Selectable singer profiles

You can keep your chosen OpenUtau singers and language-specific phonemizers in a
user-maintained registry, then select one profile when preparing a vocal render
bundle. This supports explicit Hindi, English and Hinglish voice routing without
assuming one phonemizer supports every language.

```powershell
song-builder singer-profiles --registry singer_profiles.json --brief examples/hindi_hinglish_vocal_brief.json
song-builder prepare-openutau --brief examples/hindi_hinglish_vocal_brief.json --output output/openutau-session --singer-registry singer_profiles.json --singer-profile my-multilingual-singer --check-voicebank-paths
```

The registry example is `examples/singer_profiles.example.json`. Replace its
placeholders with your real installed singer IDs, phonemizers, paths and license
details. Path checks do not prove a voicebank loads or sings correctly; a real
render and listening test remain necessary. See [Singer profiles](docs/SINGER_PROFILES.md).

## Vocal and paired vocal/instrumental workflow

Run vocal preflight first to catch missing lyrics, lyric/note-count mismatches, and language-specific
review requirements:

~~~bash
song-builder vocal-preflight --brief examples/vocal_brief.json
~~~

A successful preflight means the score can be exported, not that singing has been synthesized.
The default lyric_alignment "word" mode maps whitespace-separated words to notes. For explicit
syllable/note control, set lyric_alignment to "note" and separate each note entry with |; use +
to sustain the preceding syllable across a note. This requires manual syllabification and OpenUtau
review; it is not automatic phoneme alignment. See the OpenUtau bridge guide.

Install OpenUtau and a licensed compatible voicebank, then export an editable singing score:

~~~bash
song-builder export-openutau --brief examples/vocal_brief.json --output output/vocal.ustx --singer-id "YOUR_SINGER_ID" --phonemizer "YOUR_PHONEMIZER"
~~~

Open the .ustx in OpenUtau, inspect lyric phonemes and note timing, and render a WAV from its GUI.
Then assemble the real rendered vocal with the arrangement:

~~~bash
song-builder build --brief examples/vocal_brief.json --output output/vocal-song --vocal-wav output/rendered-vocal.wav
~~~

The package preserves vocal.wav and instrumental.wav as separate stems and creates master.wav
plus an optional FFmpeg master.mp3. See the vocal assembly guide.

The OpenUtau exporter does not claim that an unrendered project is a vocal track. Voicebank language
support and licensing vary; Hindi/Hinglish pronunciation is not guaranteed.


## Optional external singing renderer

A pluggable command adapter can invoke a separately installed singing engine, validate its
actual WAV output, and automatically assemble it with the instrumental. It never substitutes
speech TTS or a synthesized tone for a vocal performance.

~~~bash
song-builder build --brief examples/vocal_brief.json --output output/vocal-song \
  --singing-renderer "python tools/my_singing_renderer.py --manifest {manifest} --output {output}"
~~~

The renderer receives a JSON manifest containing the song brief, lyrics, generated MIDI,
arrangement, output path, and required WAV format. It must produce non-silent 44.1 kHz
16-bit PCM WAV. The adapter validates the WAV format and rejects missing, silent, malformed, or incompatible
files. Signal checks cannot prove that the renderer generated singing rather than speech or a tone;
listen to every vocal before release. Read [the external renderer protocol](docs/EXTERNAL_SINGING_RENDERER.md)
before connecting a model.

This is an adapter—not an AI model. SoulX-Singer is being evaluated separately; its
current documented inference flow needs prepared reference audio and aligned metadata,
and does not yet map directly from this project's lyrics-plus-MIDI brief. Hindi/Hinglish
support and CPU feasibility are not assumed.

## Singing engine compatibility check

Before choosing a vocal model, inspect the published capability and hardware-fit report:

~~~bash
song-builder singing-engines
song-builder singing-engines --brief examples/vocal_brief.json
~~~

The report distinguishes model claims from actual installed/rendered/auditioned status. Current candidates do not provide a verified automatic Hindi/Hinglish singing path on Intel Iris Xe. OpenUtau + DiffSinger is the most plausible local CPU route to test with a compatible voicebank, but rendering remains a desktop step until a real headless renderer passes audio tests. See [the singing engine evaluation](docs/SINGING_ENGINE_EVALUATION.md).

## Hindi and Hinglish lyrics

Hindi Devanagari lyrics and mixed Hindi/English/Hinglish lyric metadata are supported in vocal briefs. Use `hi`, `en`, and `hi-Latn` language tags. For Latin-script Hindi, mark the language explicitly because Hinglish words cannot reliably be distinguished from English by spelling alone:

~~~text
{hi}दिल से मेरा {en}I will rise {hi-Latn}mera sapna
~~~

The markers are removed from the sung text and passed as per-entry language metadata to external renderers. Run `song-builder vocal-preflight --brief examples/hindi_hinglish_vocal_brief.json` to inspect the language counts. See [Hindi/Hinglish vocal support](docs/HINDI_HINGLISH_SUPPORT.md) and [the mixed-language example](examples/hindi_hinglish_vocal_brief.json).

This provides language-aware lyric segmentation, not a Hindi phoneme model or a bundled singing voice. Actual pronunciation depends on the installed renderer and voicebank; the project does not claim automatic Hindi/Hinglish singing until an actual rendered vocal has passed listening tests.

## Genre-aware arrangement foundation

The deterministic arrangement engine now selects a distinct bass/drum groove profile for pop, rock,
hip-hop, rap, EDM, cinematic, lo-fi, ambient, Indian fusion, classical, folk, and R&B. Patterns are
normalized to bar length so they remain valid across the supported meters; section energy changes
groove velocity and density. These are editable MIDI starting points, not genre-authentic live
performances. See docs/GENRE_GROOVES.md.

## Musical meter support

Arrangements, MIDI time-signature metadata, audio duration, and OpenUtau vocal-score timing now
share support for 2/4, 3/4, 4/4, 6/8, and 12/8. See docs/METER_AWARE_ARRANGEMENTS.md.

## SoundFont and FluidSynth preflight

Before relying on a local SoundFont, inspect the basic prerequisites without modifying files:

~~~powershell
song-builder soundfont-preflight --soundfont "C:\\Audio\\SoundFonts\\my-bank.sf2"
~~~

Omit `--soundfont` to use `SONG_BUILDER_SOUNDFONT`. The check recognizes SF2 containers and
locates FluidSynth, but deliberately does not claim that audio has rendered successfully.
It does not download banks or verify their licenses or musical quality. See
[the SoundFont preflight guide](docs/SOUNDFONT_PREFLIGHT.md).

## Real SoundFont render test

After configuring FluidSynth and a licensed SF2 bank, run a short real MIDI-to-WAV test before producing a full song:

~~~powershell
song-builder soundfont-test --output output/soundfont-test.wav
~~~

Optionally provide `--soundfont`, `--sample-rate 22050`, or `--timeout 120`. The command creates a small known MIDI phrase, invokes the installed FluidSynth executable, and validates the resulting WAV. It does not install or download anything. A passing test proves that the local renderer produced technically valid non-silent audio; it does not assess patch selection, instrument realism, mix balance, or musical quality. Listen to the saved WAV before using the bank for a full production.

## Instrumental quality boundary

The built-in instrumental audio is an original CPU-synthesized preview, not a recording of real
instruments or a SoundFont production. A licensed SoundFont can be used through FluidSynth; see
docs/INSTRUMENTAL_RENDERING.md.

The final master now uses optional two-pass FFmpeg EBU R128 loudness normalization (default target
-14 LUFS integrated, -1 dBTP, 11 LU LRA). When FFmpeg is unavailable, the premaster is copied
unchanged and metadata reports the bypass. This is technical loudness management, not a full
creative mastering chain; professional release still requires listening review and a DAW pass.
See docs/MASTERING.md.

No paid API or model download is required. Third-party voicebanks and models are not bundled;
check their individual licenses and terms before commercial use.

### Mixed-language OpenUtau export

A mixed Hindi/English/Hinglish brief can now export separate sparse vocal tracks, each with its own singer and phonemizer. This respects OpenUtau's one-phonemizer-per-track model instead of pretending one voicebank handles every language. Example:

```bash
song-builder export-openutau --brief examples/hindi_hinglish_vocal_brief.json --output output/multilingual.ustx \
  --language-singer hi=YOUR_HINDI_SINGER_ID --language-phonemizer hi=YOUR_HINDI_PHONEMIZER \
  --language-singer en=YOUR_ENGLISH_SINGER_ID --language-phonemizer en="English ARPAsing" \
  --language-singer hi-Latn=YOUR_HINGLISH_SINGER_ID --language-phonemizer hi-Latn=YOUR_HINGLISH_PHONEMIZER
```

Every language used by the lyric must have a compatible installed singer and phonemizer. This creates an editable score only; it does not provide those voicebanks or automatically synthesize a vocal WAV. See [the OpenUtau mixed-language workflow](docs/OPENUTAU_SINGING_BRIDGE.md#mixed-hindi-english-hinglish-tracks).


## User-authored pronunciation lexicon (preflight)

For Hindi, English, or Hinglish words that need a specific voicebank pronunciation, copy
`examples/pronunciation_lexicon.example.json` and replace every placeholder with aliases
that actually exist in your installed voicebank. Then check exact word coverage:

```bash
song-builder pronunciation-check --brief examples/hindi_hinglish_vocal_brief.json --lexicon my-pronunciation-lexicon.json
```

The report lists matched and missing lyric entries by language, including the phoneme aliases
you supplied. Matching is exact and language-scoped; there is no guessed transliteration,
syllabification, or automatic phoneme generation. Sustain entries (`+`) are skipped.

**Important:** this is a pronunciation preparation and coverage report, not an OpenUtau
phonemizer. It does not inject unverified phoneme overrides into USTX. Confirm each alias
against the selected voicebank, enter/review phonemes in OpenUtau, render a real WAV, and
audition it. A complete lexicon report means every lyric entry has a user-supplied mapping;
it does not prove that the voicebank can sing it correctly.


## Local singing-engine and hardware compatibility report

Run a best-effort, read-only compatibility inspection before choosing a model:

~~~bash
song-builder singing-engines
song-builder singing-engines --brief examples/hindi_hinglish_vocal_brief.json
~~~

The report detects basic host facts and optional CUDA/DirectML package availability without installing packages or downloading model weights. It distinguishes detected hardware from verified model execution. Intel Iris Xe is reported as unknown rather than guessed, and every candidate remains not production-ready until a real vocal is rendered and auditioned. See [the singing engine evaluation](docs/SINGING_ENGINE_EVALUATION.md) for the evidence and limits.


## Rendered vocal signal-quality check

After exporting and rendering a vocal, inspect its technical signal before assembling the song:

~~~bash
song-builder vocal-audio-check --wav output/rendered-vocal.wav
song-builder vocal-audio-check --wav output/rendered-vocal.wav --expected-duration 180
~~~

The report checks PCM16 WAV structure, peak/RMS, possible clipping, DC offset, leading/trailing silence, mostly-silent windows, and duration mismatch. Song builds also include these diagnostics in `metadata.json`. Warnings are review prompts, not proof of bad singing; a signal report cannot determine whether audio is sung, intelligible, in tune, or musically good. Listen to the complete vocal before release.


## Prepare a complete OpenUtau render handoff

Create a folder containing the vocal score, reference MIDI, arrangement data, source lyrics, language-to-singer/phonemizer manifest, and a practical render checklist:

~~~bash
song-builder prepare-openutau --brief examples/hindi_hinglish_vocal_brief.json --output output/openutau-session --language-singer hi=YOUR_HINDI_SINGER_ID --language-phonemizer hi=YOUR_HINDI_PHONEMIZER --language-singer en=YOUR_ENGLISH_SINGER_ID --language-phonemizer en=YOUR_ENGLISH_PHONEMIZER --language-singer hi-Latn=YOUR_HINGLISH_SINGER_ID --language-phonemizer hi-Latn=YOUR_HINGLISH_PHONEMIZER
~~~

This prepares assets only; it does not install voicebanks or render vocals. See [OpenUtau render bundle guide](docs/OPENUTAU_RENDER_BUNDLE.md).


### Combine multilingual OpenUtau vocal exports

After rendering each language track separately in OpenUtau, combine the WAVs into one aligned vocal stem:

```bash
song-builder mix-openutau-tracks --manifest output/openutau-session/render-manifest.json \
  --track-wav hi=output/Hindi.wav --track-wav en=output/English.wav \
  --track-wav hi-Latn=output/Hinglish.wav --output output/vocals-combined.wav
```

The command requires one PCM16 WAV per manifest language and a common sample rate. It aligns at
time zero, pads shorter tracks, and applies peak-safety gain only. It cannot infer offsets or
verify singing quality; listen to the combined vocal before using it with `song-builder build`.
See [the detailed render handoff guide](docs/OPENUTAU_RENDER_BUNDLE.md).


## Local OpenUtau + DiffSinger preflight

After installing OpenUtau and a properly licensed compatible singer, inspect the local setup without changing files:

~~~powershell
song-builder openutau-preflight
~~~

Use --app-path and --singers-dir for portable/custom installations. This inventory is not a render test and intentionally never reports ready-to-render. Follow [the CPU-first local setup and render gate](docs/OPENUTAU_DIFFSINGER_LOCAL_SETUP.md) to create a short USTX, render it in OpenUtau, and audition the actual WAV. CPU rendering is the documented default; Intel Iris Xe acceleration is not assumed.


### Cloud lyric providers

You can use Gemini or Groq instead of installing Ollama. Set `GEMINI_API_KEY` or
`GROQ_API_KEY`, then select `--provider gemini` or `--provider groq`. The default
`--provider auto` prefers Gemini, then Groq, then local Ollama. It never silently
fails over after a provider error. Free-tier quotas and eligible models are provider
controlled. See [AI lyric generation](docs/AI_LYRIC_GENERATION.md).


## Music trend research

Research a current India public chart and produce an evidence-aware report before writing
a new song:

~~~powershell
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/music_research_report.json
~~~

Use `--country us`, `--limit 50`, `--provider groq`, or `--reference-notes notes.txt`
to customize the analysis. The free Apple Music RSS chart provides metadata only; the
report does not pretend to have listened to songs or read their lyrics. User-supplied
listening notes can support deeper script/storytelling comparisons. See
[Music trend research](docs/MUSIC_TREND_RESEARCH.md).


## One-command research-led songwriting

Run the complete research-to-lyrics stage with the cloud keys configured as environment variables
(or GitHub Actions secrets):

```powershell
$env:GEMINI_API_KEY = "your-key"
song-builder research-and-write --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --provider auto
```

The command stores the research snapshot and report beside the lyric output by default. Choose
`--country us`, `--limit 50`, `--provider groq`, or `--reference-notes notes.txt` as needed.
The report's artist and track listings are not copied into the lyric prompt; only aggregate,
evidence-bounded findings and original creative direction are used. See
[the integrated workflow guide](docs/RESEARCH_DRIVEN_SONGWRITING.md).


## Qualify a real singing renderer in GitHub Actions

After configuring the optional `SONG_BUILDER_SINGING_RENDERER` Actions secret, open
**Actions → Qualify Singing Renderer → Run workflow**. Choose the English or Hindi/Hinglish
60-second fixture. The workflow invokes the configured backend on the GitHub-hosted CPU runner,
checks the returned WAV, preserves the vocal stem, and uploads a qualification artifact.

This is an execution and audio-format gate, **not** an automatic singing-quality detector.
A successful run does not prove that the WAV contains singing, correct pronunciation, or a
musically acceptable performance. Each language profile still requires listening evaluation.
The workflow does not install or bundle a singing model; the renderer and all required assets
must already be available on the runner. See
[GitHub Actions song creation](docs/GITHUB_ACTIONS_SONG_CREATION.md).
