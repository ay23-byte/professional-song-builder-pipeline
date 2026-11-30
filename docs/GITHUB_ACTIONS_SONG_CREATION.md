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
- `KAGGLE_USERNAME` plus either `KAGGLE_API_TOKEN` (recommended) or `KAGGLE_KEY` only when you want to use the optional Kaggle GPU provider.
- `LIGHTNING_API_KEY`, `LIGHTNING_USER_ID`, and `LIGHTNING_TEAMSPACE` only when you want to enable the optional Lightning AI T4 fallback. Set `LIGHTNING_TEAMSPACE` to the exact `owner/teamspace` slug from your Lightning dashboard.

Kaggle and Lightning credentials are **not required** to start the workflow or to build instrumental songs. For vocal/both requests, the workflow tries configured Kaggle first (15-minute queue limit), then Lightning AI if Kaggle is unavailable or fails. If neither provider is configured or can allocate a GPU, the workflow reports the blocked singing stage and preserves the generated files in the artifact.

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

**Kaggle and Lightning AI are optional execution providers, not singing engines.** HeartMuLa 3B remains the required actual singing engine. Instrumental-only runs do not need either provider.

The workflow attempts providers in this order:

1. **Kaggle** when Kaggle credentials are configured. It checks authentication, submits a private HeartMuLa kernel, and waits up to **15 minutes** for GPU allocation. If the queue stays busy or the render fails, it moves to Lightning.
2. **Lightning AI T4 Studio** when its three Actions secrets are configured. It starts a T4 Studio through the official Lightning SDK, uploads the same HeartMuLa render script, runs the generation, downloads the MP3 and render report, and stops the Studio in a `finally` cleanup path.
3. If neither provider is configured or succeeds, the vocal stage fails visibly. The workflow never substitutes speech TTS, an instrumental preview, MIDI, or placeholder audio for singing.

### Lightning AI free-credit setup

Lightning AI documents a free account with no card required, phone verification, and **5 starter credits**; its documentation says adding a card unlocks 25 additional credits. GPU usage consumes credits, and availability depends on account and region. These starter credits are not a guaranteed recurring free GPU allowance. Do not add a payment card or purchase credits if you want to keep this pipeline at zero spend. When the free credits are exhausted, Lightning may reject the GPU request; the workflow then fails clearly rather than switching to paid compute.

One-time setup:
1. Create a free account at https://lightning.ai and complete the platform's required phone verification if offered for your region.
2. In Lightning, open **Global settings → Keys** and create an API key.
3. Copy your Lightning user ID and API key. Do not paste either into chat or a workflow file.
4. Identify your personal Teamspace slug in the dashboard. It must be in `owner/teamspace` format.
5. In GitHub, open **Settings → Secrets and variables → Actions** and add:
   - `LIGHTNING_API_KEY`
   - `LIGHTNING_USER_ID`
   - `LIGHTNING_TEAMSPACE`
6. Keep billing disabled / do not add a payment card or buy credits if you require a strict zero-spend setup.

The provider requests one T4 GPU, caps the Studio runtime at 90 minutes, and stops the Studio after the render to release the machine. The first full render is still a qualification test: GPU capacity, free-credit balance, package compatibility, VRAM, and audio output must all pass. A configured API key does not guarantee that the account has remaining free credits or that a T4 is available.

Official Lightning documentation:
- Free account, authentication and credits: https://api.lightning.ai/docs/platform/overview/getting-started/
- SDK Studio lifecycle and file transfer: https://lightning.ai/docs/sdk/stable/api/studio
- T4 machine selector: https://lightning.ai/docs/sdk/stable/api/machine

### Other free-provider limits

Hugging Face ZeroGPU currently documents five GPU minutes per day for free personal accounts and requires Gradio Spaces; that is not treated as enough for full-song HeartMuLa generation. Google Colab's free resources are not guaranteed and the free tier is primarily interactive. Modal's GPU documentation requires a valid payment method on file, so it is excluded from the zero-card path. No provider is advertised as an unlimited, guaranteed free GPU.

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
