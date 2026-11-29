# Local AI lyric generation

Song Builder can generate original structured lyrics through a locally running
[Ollama](https://ollama.com/) server. The integration uses Python's standard
library HTTP client and adds no paid API dependency. No cloud fallback is used.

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
