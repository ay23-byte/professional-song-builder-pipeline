# Research-led songwriting director

PR #27 connects the existing public-chart research stage to original lyric generation. It
turns the two independent steps into a repeatable workflow:

1. Fetch a current public chart snapshot (default: India, top 25) from Apple's free RSS feed.
2. Ask Gemini or Groq to produce an evidence-aware report for the current song brief.
3. Validate the report schema before it is used.
4. Pass only aggregate findings and original creative recommendations into the lyric prompt.
5. Generate and validate structured lyrics in the requested languages.
6. Save the research report, lyrics, and a lyric-validation sidecar with research provenance.

## One-command workflow

Set `GEMINI_API_KEY` or `GROQ_API_KEY` in your environment, then run:

```powershell
song-builder research-and-write --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --provider auto
```

The command creates:

- `output/new-song/music_research_report.json`
- `output/new-song/lyrics.txt`
- `output/new-song/lyrics.txt.json`

The research report defaults to `music_research_report.json` in the lyrics output directory.
Use `--research-output` to choose another path.

Options:

```powershell
song-builder research-and-write --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --country in --limit 50 --provider groq --reference-notes notes.txt
```

The `--model` option overrides the model for both analysis and lyric generation. Provider
`auto` prefers Gemini when `GEMINI_API_KEY` is set, otherwise Groq. Provider failures do not
silently fall back to another provider.

## Reuse a report

You can fetch research once, inspect it, and use it for multiple lyric drafts:

```powershell
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/research/music_research_report.json
song-builder generate-lyrics --brief examples/hindi_hinglish_vocal_brief.json --output output/draft/lyrics.txt --provider gemini --research-report output/research/music_research_report.json
```

The report is schema-validated. Invalid or incomplete reports stop lyric generation before an
AI provider is called. The lyric sidecar records source, country, timestamp, chart-entry count,
creative direction used, and evidence limitations.

## Originality and evidence safeguards

- Raw chart track titles and artist names are not sent into the lyric-generation prompt.
- The prompt receives aggregate trends and high-level recommendations only.
- Recommendations are broad and non-exclusive; the system explicitly forbids imitation of
  a named singer/artist, lyrics, hooks, melodies, or distinctive song expression.
- Chart metadata does not prove what a song sounds like or what its lyrics say. The report's
  evidence boundary and confidence limitations are retained in the prompt and output sidecar.
- User-supplied listening notes can inform the research analysis. They must be notes the user
  is permitted to provide; the pipeline does not scrape or reproduce copyrighted lyrics/audio.
- AI recommendations remain advisory. Human review of lyrics, cultural nuance, rhyme, and
  singability is still necessary.

## GitHub Actions

The manual `Research-led Songwriting` workflow accepts a song brief, country, chart size, and
provider. It uses repository secrets `GEMINI_API_KEY` and `GROQ_API_KEY`, then uploads the
research report and lyric files as an artifact. It does not expose API keys in logs.

## Scope boundary

This PR automates research-to-lyrics only. It does not generate melody, arrangement audio,
phonemes, singing WAV, or a mastered song. Actual singing still requires a compatible singing
renderer and a real rendered vocal that passes technical checks and listening review. It also
does not claim to have listened to chart songs: the default Apple RSS source is metadata only.
