# Create songs entirely in GitHub Actions

Use the repository's **Actions** tab. No VS Code, local Python installation,
local model, or local command is required.

1. Open **Actions → Create Original Song**.
2. Select **Run workflow** on the `main` branch.
3. Enter the title, theme, song type, languages, duration, and chart country.
4. Choose Gemini, Groq, or automatic provider selection.
5. Run the workflow and open its run page.
6. Download the `song-builder-output` artifact when the job finishes.

## Required repository secrets

Add at least one key in **Settings → Secrets and variables → Actions**:

- `GEMINI_API_KEY`
- `GROQ_API_KEY`

The workflow never prints secret values. `auto` prefers Gemini when its key is
present, otherwise Groq. If the selected provider fails due to quota, model,
authentication, or network problems, the run fails visibly rather than silently
changing providers. Free-tier quotas and availability are controlled by the
provider and are not guaranteed.

## What is generated

The run uses the existing research-led creation command:

1. Fetch a current Apple Music chart metadata snapshot for the selected country.
2. Ask the selected AI provider for evidence-bounded trend analysis.
3. Select an original creative direction (genre, mood, tempo, key, meter).
4. Generate original lyrics for vocal/both songs.
5. Compose the arrangement and create MIDI, lyric alignment, and prosody reports.
6. Build an instrumental package, or prepare the vocal score/handoff files.

The artifact includes the brief, research report, song direction, lyrics, and
whatever arrangement/audio/package files were successfully generated. FFmpeg
is installed on the GitHub-hosted runner so supported mastering and MP3 export
steps can run.

## Important singing limitation

This workflow runs on a clean GitHub-hosted Ubuntu runner. It does not have
access to voicebanks or applications installed on your personal computer.
There is currently no bundled, verified, unattended Hindi/English/Hinglish
singing renderer in this repository. Therefore:

- **Instrumental:** produces a synthesized instrumental preview/package.
- **Vocal or both:** produces AI lyrics, arrangement, MIDI, alignment and
  diagnostics; without a configured real singing renderer it stops at the
  honest `lyrics_and_arrangement_ready_singing_renderer_required` status.
- It never labels speech TTS, an unrendered OpenUtau score, or a placeholder as
  actual singing.

A later GitHub-only singing-engine phase must add a runner-compatible,
license-compatible singing model and pass real audio tests for each language
before the workflow can claim a finished vocal master. No local IDE step will
be introduced as a workaround.

## Artifact retention

GitHub Actions stores the `song-builder-output` artifact for 14 days. Download
it from the completed workflow run page. The workflow does not publish or upload
songs anywhere else.
