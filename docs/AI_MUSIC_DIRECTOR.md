# AI Music Director

The AI Music Director turns a validated song brief plus an existing
`music_research_report.json` into a reusable creative direction. It chooses
one supported genre, mood, BPM, key and time signature, plus a short arrangement
concept. It writes:

- `song_direction.json`: selected direction, provider/model, research provenance,
  originality guardrails and evidence limitations.
- `directed_brief.json`: a copy of the input brief with only genre, mood, BPM,
  key and time signature updated.

## Run

First create a research report:

```powershell
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/music_research_report.json
```

Then choose the style automatically:

```powershell
song-builder music-director --brief examples/hindi_hinglish_vocal_brief.json --research-report output/new-song/music_research_report.json --output output/new-song --provider auto
```

`auto` prefers Gemini when `GEMINI_API_KEY` exists, otherwise Groq when
`GROQ_API_KEY` exists. The default models are the same as the research stage.
You may set `--provider gemini` or `--provider groq`, override `--model`,
or adjust `--timeout`. No provider error is silently retried through another
provider. Provider free-tier quotas and model availability can change.

Use the resulting directed brief with the existing lyric workflow:

```powershell
song-builder research-and-write --brief output/new-song/directed_brief.json --output output/new-song/lyrics.txt --research-output output/new-song/music_research_report.json --provider auto
```

## Safety and evidence boundary

The director receives only aggregate findings from the validated research report;
raw chart track titles and artist names are not forwarded. The report is metadata-led:
it does not contain audio or lyrics, so the director must not claim to have heard
a reference track or inspected its script. User-provided listening notes can enrich
the earlier research report, but the system still extracts broad, non-exclusive
creative ideas rather than imitating a named artist or song.

The original title, theme, language tags, code-switching setting, duration, song
type and vocal style are preserved. The model-selected genre, mood, tempo, key
and meter are checked against the project's supported schema. Invalid model output
fails explicitly instead of being silently repaired.

This stage selects creative parameters; it does not generate lyrics, compose a
melody, render instruments, synthesize singing, or guarantee a commercially
successful style. It is a reproducible handoff: once `directed_brief.json`
exists, downstream stages use those exact selected values without asking the
model to choose them again.
