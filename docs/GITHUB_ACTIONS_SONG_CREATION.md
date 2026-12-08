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

- `GEMINI_API_KEY` or `GROQ_API_KEY` (at least one is required for AI research and lyrics).
- `KAGGLE_USERNAME` plus either `KAGGLE_API_TOKEN` (recommended) or `KAGGLE_KEY` only when you want to use the optional Kaggle GPU provider for HeartMuLa singing.

Kaggle credentials are **not required** to start the workflow or to build instrumental songs. If they are absent, the workflow still completes research, lyrics, and arrangement preparation; a vocal/both request then stops at the singing stage with a clear provider-unavailable error and preserves the generated files in the artifact.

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
6. Build an instrumental package, or prepare the vocal brief/lyrics for remote full-song generation.

The artifact includes the brief, research report, song direction, lyrics, and
whatever arrangement/audio/package files were successfully generated. FFmpeg
is installed on the GitHub-hosted runner so supported mastering and MP3 export
steps can run.

## Optional real singing renderer hook

The workflow also reads the optional Actions secret `SONG_BUILDER_SINGING_RENDERER`.
If it is set, its command template is passed to the existing external singing
renderer adapter. The command must be executable on the Ubuntu runner and must
include both `{manifest}` and `{output}` placeholders. Optional placeholders are
`{midi}`, `{lyrics}`, and `{arrangement}`. The adapter invokes the command without
a shell, enforces the configured timeout, and rejects missing, silent, malformed,
or non-PCM16 WAV output. It still cannot prove that the WAV contains singing;
listening review remains necessary.

This secret is an integration hook, **not a bundled singing engine**. A compatible
renderer program, its dependencies, model weights, and a voice/language model must
already be available to the GitHub runner. Do not put API keys or other credentials
inside the command string; use separate Actions secrets and a renderer that reads
them from environment variables. Never use a speech TTS engine as a singing backend.

The standard `ubuntu-latest` runner does not provide a dedicated NVIDIA GPU. GitHub's
published standard-runner specifications differ by repository visibility and plan;
GPU-powered larger runners are a separate, paid/eligible feature. The zero-paid
workflow therefore cannot assume CUDA or GPU inference. A CPU-capable renderer still
has to pass an actual GitHub Actions render test before it can be recommended.

## Important singing limitation

HeartMuLa 3B is the required actual singing engine for vocal/both songs. It is not bundled into the GitHub runner; the model and codec are fetched by the remote GPU runtime. The workflow never substitutes speech TTS, an instrumental preview, MIDI, or placeholder audio for a requested vocal performance.

**Kaggle is an optional execution provider, not the singing engine.** It is currently the only integrated free GPU execution path for HeartMuLa in this repository. If Kaggle credentials are not configured, the workflow still performs AI research, music direction, lyric writing, and arrangement preparation. A vocal/both run then reports that no supported HeartMuLa GPU provider is available and uploads the intermediate files. Instrumental-only runs do not need Kaggle.

When Kaggle is configured, the workflow:
1. Checks Kaggle authentication after lyrics and arrangement preparation (not before AI generation).
2. Submits a private HeartMuLa kernel.
3. Checks the initial GPU queue for up to **15 minutes**. Once Kaggle reports the kernel running, polling can continue for up to **2 hours total** from submission. The remote kernel also receives a two-hour execution limit.
4. If a GPU is allocated, renders and validates the MP3 and downloads the render report.
5. If Kaggle remains queued, fails with a capacity/queue diagnostic. It does not silently fall back to CPU or fake a vocal.

Free GPU allocation is not guaranteed. Kaggle's own documentation notes that free GPU notebooks can be queued during busy periods: https://www.kaggle.com/docs/notebooks. The shorter queue deadline is intentional: a queued job is not a generated song.

### Alternative free GPU providers

No second provider is currently qualified for unattended HeartMuLa full-song generation. Hugging Face ZeroGPU is not treated as a drop-in replacement: its free tier has a five-minute daily GPU quota and requires a Gradio Space; Google Colab's free resources are not guaranteed and its free tier prioritizes interactive notebook use. See the provider documentation before relying on either service:
- https://huggingface.co/docs/hub/main/spaces-zerogpu
- https://research.google.com/colaboratory/faq.html

The provider interface should only be expanded after a candidate can be triggered from GitHub Actions, run the HeartMuLa model within free limits, return the MP3 automatically, and pass the same audio validation. Until then, the pipeline reports provider unavailability honestly.

### Audio and language-quality gate

The HeartMuLa render report records `singing_content_verified: false` and `language_pronunciation_verified: false`. A valid MP3 proves that audio was generated and decoded; it does not prove that the result contains intelligible singing or accurate Hindi/Hinglish pronunciation. Listen to the generated audio and check lyric intelligibility, actual singing (not speech), Hindi phonemes, English pronunciation, code-switching, melody, timing, and vocal/instrument balance. The current integration generates a full mix and does not claim separate vocal and instrumental stems.

## Artifact retention

GitHub Actions stores the `song-builder-output` artifact for 14 days. Download
it from the completed workflow run page. The workflow does not publish or upload
songs anywhere else.


## Qualify a renderer before using it for full songs

Use **Actions → Qualify Singing Renderer → Run workflow** after configuring the
`SONG_BUILDER_SINGING_RENDERER` repository secret. Select either the English or
Hindi/Hinglish fixture. The workflow:

1. Checks that the renderer command is configured.
2. Builds a 60-second vocal fixture using the existing project arrangement and lyric inputs.
3. Invokes the configured renderer through the no-shell adapter.
4. Rechecks the preserved `vocal.wav` and verifies the build metadata.
5. Uploads the brief, manifest, renderer output, vocal stem, and metadata as a 14-day artifact.

A successful run proves only that the configured command executed and returned a valid,
non-silent WAV in the required format. The adapter explicitly keeps
`singing_content_verified: false`: audio format and signal checks cannot distinguish singing
from speech, noise, or a tone. Listen to the artifact and evaluate melody, lyric intelligibility,
pronunciation, timing, artifacts, and mixed-language transitions before approving that engine
for the selected language.

**Runner constraint:** this workflow uses standard GitHub-hosted `ubuntu-latest` CPU resources.
It does not install a model, download voicebanks, create a GPU, or access software on your
personal computer. The renderer executable, dependencies, model weights, and voice/language
assets must already be available on that runner. A command that only exists on your Windows PC
will not work here. The workflow is a qualification gate, not a bundled singing engine.
