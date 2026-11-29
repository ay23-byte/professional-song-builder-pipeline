# Local AI lyric generation

Song Builder can generate original structured lyrics through a local
[Ollama](https://ollama.com/) server or the optional Gemini and Groq APIs. All
providers use Python's standard library HTTP client; no paid API dependency is
required. Provider selection is explicit or automatic based on configured keys.

## Install and start a local model

Install Ollama separately, then pull a small instruction model suitable for the
available RAM. A reasonable starting point for a 16 GB CPU-only computer is:

```powershell
ollama pull qwen2.5:3b
ollama serve
```

Model memory use and generation speed depend on quantization and context length.
The model is not bundled or downloaded automatically by Song Builder. If this
model is too slow, try a smaller quantized model supported by your Ollama install.
The default model can be overridden with `--model` or
`SONG_BUILDER_LYRICS_MODEL`.

## Generate lyrics

Use a vocal or both brief with `lyrics_mode: "generate"`:

```powershell
song-builder generate-lyrics --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt
```

Optional settings:

```powershell
song-builder generate-lyrics --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --model qwen2.5:3b --base-url http://127.0.0.1:11434 --timeout 300
```

Environment overrides:

- `SONG_BUILDER_OLLAMA_URL`: local Ollama base URL (default `http://127.0.0.1:11434`)
- `SONG_BUILDER_LYRICS_MODEL`: model name (default `qwen2.5:3b`)

The command writes the lyrics text and a JSON sidecar report. The report records
the model/provider and validates section structure and language tags. Review the
lyrics before using them in a vocal score.

## Multilingual behavior and limitations

The prompt asks for Hindi Devanagari (`hi`), English (`en`) and Latin-script
Hinglish (`hi-Latn`) markers. Mixed-language markers are parsed by the existing
language-aware lyric parser. The model can still make language, grammar, rhyme,
or cultural mistakes; validation is structural, not a guarantee of literary
quality. It does not automatically syllabify lyrics, align words to notes,
translate between languages, create phonemes, compose a melody, or synthesize
singing. Actual voicebank pronunciation and sung WAV generation remain separate
steps requiring a compatible real singing engine and listening review.

## Privacy and cost

Inference runs against the local Ollama endpoint. Song ideas and lyrics are not
sent to a paid API by this integration. Ollama may download model weights when
you explicitly pull a model; check the model's license and terms before use.


## Cloud API providers (Gemini and Groq)

Local Ollama remains available, but it is optional. You can use either cloud provider
for lyric drafting without running a local model. Set the API keys as environment
variables or GitHub Actions secrets; never commit them:

- `GEMINI_API_KEY`
- `GROQ_API_KEY`

Examples:

```powershell
$env:GEMINI_API_KEY = "your-key"
song-builder generate-lyrics --brief examples/ai_lyrics_brief.json --output output/lyrics.txt --provider gemini

$env:GROQ_API_KEY = "your-key"
song-builder generate-lyrics --brief examples/ai_lyrics_brief.json --output output/lyrics.txt --provider groq
```

Provider selection:

- `--provider gemini`: use Gemini.
- `--provider groq`: use Groq.
- `--provider local`: use the local Ollama endpoint.
- `--provider auto` (default): choose Gemini if its key is set, otherwise Groq if its key
  is set, otherwise local Ollama.

Auto mode selects once based on configured keys. It does not silently switch providers
after an authentication, quota, model, or network error. This prevents unexpected API
usage. Override model IDs with `--model`. Cloud free-tier access, eligible models, and
rate limits are controlled by the provider and can change; the project does not enable
billing or intentionally call a paid model. Check your provider dashboard before use.

Cloud requests send the song brief and prompt to the selected provider. Check its data
handling terms before sending private or unpublished lyrics. The output is still only
a structured lyric draft; no melody, phonemes, or actual singing audio is generated.


## Use music research as songwriting guidance

A prior evidence-aware report can be supplied directly to lyric generation:

```powershell
song-builder generate-lyrics --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --provider gemini --research-report output/new-song/music_research_report.json
```

The report is schema-validated before any model request. The lyric prompt receives only aggregate
trend findings, broad creative direction, and evidence limitations; raw chart track titles and
artist names are intentionally excluded. The JSON lyric sidecar records the research provenance
and creative direction that informed the draft. For a single command that fetches a fresh chart,
analyzes it, and writes lyrics, use `song-builder research-and-write`. See
[Research-led songwriting](RESEARCH_DRIVEN_SONGWRITING.md).
