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
- `KAGGLE_USERNAME`
- `KAGGLE_KEY`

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

This workflow runs on a clean GitHub-hosted Ubuntu runner. It does not have
access to voicebanks or applications installed on your personal computer.
There is currently no independently listening-verified Hindi/English/Hinglish
singing renderer in this repository. The Kaggle HeartMuLa integration below is the
first real lyrics-conditioned full-song backend, but language pronunciation remains unverified. The optional renderer secret only enables a
compatible renderer if you supply one; it does not create or install that engine.
Therefore:

- **Instrumental:** produces a synthesized instrumental preview/package.
- **Vocal or both:** generates AI lyrics and arrangement, then dispatches the
  lyrics to HeartMuLa on Kaggle for a full-song MP3. The first GPU execution is
  still required to validate the runtime and audio quality.
- It never labels speech TTS, an unrendered OpenUtau score, or a placeholder as
  actual singing.

The remote HeartMuLa render is now integrated for vocal/both requests. The first
Kaggle run and language-specific listening checks are still required before the
pipeline can claim production-ready Hindi, English, or Hinglish vocals. No local
IDE step will be introduced as a workaround.


## Free remote GPU singing and full-song generation

Vocal and `both` runs now dispatch the generated lyrics and creative direction to a
**private Kaggle GPU kernel** running the Apache-2.0 HeartMuLa 3B release. The
kernel downloads the public HeartMuLa model and codec, uses FP16 with lazy loading
on Kaggle's free dual-T4 GPU path, generates a lyrics-conditioned full-song MP3,
and returns only the MP3 and a small render report to GitHub Actions. Model weights
and temporary source files stay in Kaggle's temporary directory rather than the
downloadable output bundle.

Add these two repository Actions secrets before running a vocal song:

1. Open Kaggle **Settings → API → Create New Token** and securely obtain the
   Kaggle username and API key.
2. In this repository open **Settings → Secrets and variables → Actions**.
3. Create `KAGGLE_USERNAME` with the Kaggle username and `KAGGLE_KEY` with the
   API key. Never paste the key into a workflow file, notebook, issue, or chat.

The workflow submits a private kernel, polls its run status, downloads
`heartmula_song.mp3`, and includes it in `song-builder-output`. The GitHub runner
does not silently fall back to CPU, speech TTS, MIDI, or placeholder audio if the
Kaggle GPU job fails.

**Free-tier caveats:** Kaggle controls free GPU quota and availability. GPU
sessions can be queued during busy periods, and a successful dispatch is not a
guarantee that a GPU will be allocated. The current bridge requests the
`NvidiaTeslaT4` accelerator and uses FP16 plus lazy loading; if Kaggle changes
the available accelerator identifiers or denies the account GPU quota, the
workflow will fail visibly. This is not paid compute and no billing secret is
used.

**Language and audio-quality gate:** HeartMuLa is a multilingual lyrics-conditioned
music-generation model, but its published language examples do not constitute
proof of Hindi or Hinglish pronunciation quality. The workflow records
`singing_content_verified: false` and
`language_pronunciation_verified: false`. Listen to the generated audio and
check lyric intelligibility, actual singing (not speech), Hindi phonemes,
English pronunciation, Hindi-English code-switching, melody, timing, and
instrument/vocal balance. Do not treat a successful MP3 download as proof that
all languages passed. The generated MP3 is a full mix; this integration does not
claim separate vocal and instrumental stems.

The current HeartMuLa stage is the first real full-song rendering backend.
Instrumental-only requests continue through the existing instrumental path.
The first successful Kaggle run is still required to validate the model install,
GPU memory behavior, and the audio result on your Kaggle account.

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
