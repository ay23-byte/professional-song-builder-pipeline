# AI lyric generation

PR #24 adds text-only lyric generation through Google Gemini or Groq. No local model is
required, and the implementation uses Python's standard library for HTTP requests.

## Configure a provider

Set one or both environment variables. Keep keys in environment variables or GitHub Actions
Secrets; never commit keys to the repository.

PowerShell:

~~~powershell
$env:GEMINI_API_KEY = "your-key"
$env:GROQ_API_KEY = "your-key"
~~~

GitHub Actions secrets can be named `GEMINI_API_KEY` and `GROQ_API_KEY`. The workflow
must explicitly map secrets into environment variables for the generation step.

## Generate lyrics

~~~bash
song-builder generate-lyrics --brief examples/vocal_brief.json --output output/lyrics.txt
song-builder generate-lyrics --brief examples/vocal_brief.json --output output/lyrics.txt --provider gemini
song-builder generate-lyrics --brief examples/vocal_brief.json --output output/lyrics.txt --provider groq
~~~

With `--provider auto`, Gemini is selected when `GEMINI_API_KEY` exists; otherwise Groq is
selected when `GROQ_API_KEY` exists. Auto-selection does not silently retry a different
provider after quota, authentication, or network errors. This avoids hiding failures and
unexpected provider usage. Use `--model` to override the documented default model ID and
`--timeout` to change the request timeout.

Free tiers are quota-limited and model availability can change. The project does not upgrade
accounts, enable billing, or make paid requests intentionally. Check the provider dashboard
for current quotas and model access.

## Scope and quality boundary

This command creates a lyric draft from the song brief. It does not translate, compose a melody,
create MIDI, generate a voice, or render singing. Generated lyrics should be reviewed for
meaning, rhyme, cultural nuance, pronunciation, and originality before release. The selected
singing engine still needs compatible Hindi, English, or Hinglish voicebanks/phonemizers.
