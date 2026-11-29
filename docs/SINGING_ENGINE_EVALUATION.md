# Singing engine evaluation and hardware fit

The report separates published capabilities, detected local hardware, installed dependencies,
actual rendering, and human listening review.

## Run the compatibility report

~~~bash
song-builder singing-engines
song-builder singing-engines --brief examples/hindi_hinglish_vocal_brief.json
~~~

The command performs best-effort local inspection only. It does not install packages, download
model weights, access a cloud service, or change system settings. It reports OS, processor string,
logical CPU count, total RAM when available, Python version, PyTorch/CUDA availability,
nvidia-smi presence, and whether the torch_directml package is present.

Important detection limits:

- A DirectML package being installed does not prove a compatible GPU is available.
- CUDA availability does not prove that a model's VRAM requirement is met.
- Intel Iris Xe is not reliably identified by this lightweight cross-platform probe; it is
  reported as unknown rather than guessed from the CPU name.
- Missing optional PyTorch means CUDA availability is unknown, not necessarily absent.
- A host fit is a screening result, not a successful model execution.

## Candidate matrix

| Candidate | Role / input | Published language evidence | Hardware and workflow assessment |
|---|---|---|---|
| OpenUtau + DiffSinger | Score-conditioned singing from a USTX project and compatible voicebank | Voicebank and phonemizer dependent | OpenUtau documents CPU rendering by default. Best local CPU path to test, but its documented workflow is desktop rendering. |
| SoulX-Singer | Score/MIDI or melody-conditioned singing with prepared prompt audio and aligned metadata | Mandarin, English, Cantonese | Official example is CUDA-oriented; no verified Intel Iris Xe CPU path. |
| VocalRender | Score-native lyrics/syllables, MIDI pitch/note values, tempo, and singing reference | Primarily Mandarin in released checkpoints | Full inference requires CUDA; checkpoints are about 9.5 GB each. |
| YuE2 | Style/lyrics-to-complete-song generation | Hindi/Hinglish unverified | Current guide specifies a BF16-capable NVIDIA GPU with 24 GB VRAM and Python 3.12. It is not a drop-in vocal-stem renderer. |
| TCSinger 2 | Multilingual score/style-conditioned singing | Exact checkpoint language coverage, especially Hindi/Hinglish, unverified | Requires a trained checkpoint plus VAE/encoders/vocoder; official quick start uses CUDA 12.1. Example items are limited to 20 seconds. |
| YingMusic-Singer-Plus | Melody-guided lyric editing from an existing sung reference | Chinese and English | Promising English manual experiment, but needs clean reference singing and published environments target NVIDIA GPU. Public demo is not a guaranteed production API. |
| TechSinger | Technique-controllable multilingual singing synthesis | Hindi/Hinglish unverified | Research code/checkpoints; quick start expects NVIDIA GPU, CUDA and cuDNN. |
| FreeSVC | Singing voice conversion | Multilingual conversion research; Hindi quality unverified | Requires an already-sung source vocal; cannot synthesize from lyrics and MIDI alone. |
| SoulX-Singer-SVC | Singing voice conversion | Language-agnostic conversion claim, not Hindi text-to-singing evidence | Requires an existing sung performance; cannot replace singing synthesis. |

## Important distinction: synthesis versus conversion versus speech

- **Singing synthesis** creates a sung performance from lyrics and score/melody. This is the missing core stage.
- **Singing voice conversion (SVC)** changes the timbre of an already-sung vocal. FreeSVC and SoulX-Singer-SVC are in this category; they cannot create the first singing performance from text and MIDI.
- **Speech TTS** speaks text. VoxCPM2 supports Hindi speech, but it is not a singing synthesizer and must not be substituted for the vocal stem.

The YingMusic-Singer-Plus public demo can be used for a manual English experiment, but it requires an existing clean melody vocal reference and does not provide a guaranteed free production API. TCSinger 2 requires prepared trained model assets and its official quick start specifies CUDA 12.1. TechSinger also expects NVIDIA/CUDA hardware. None is a direct, verified fit for the current CPU-first workflow.

## Recommended route for CPU-first Windows

1. Keep OpenUtau + DiffSinger as the first local candidate because OpenUtau documents CPU rendering.
2. Install only a voicebank, phonemizer, and vocoder whose individual licenses permit the intended use.
3. Export a short score from this project and render it in OpenUtau.
4. Test English, Hindi Devanagari, and Hinglish separately. Do not infer Hindi support from a language label or a Latin-script phonemizer.
5. Listen for lyric intelligibility, consonants, pitch accuracy, timing, artifacts, and whether the result is unmistakably singing.
6. Only after a real vocal WAV passes review should a headless renderer adapter be implemented and marked tested.

## Production-readiness gate

An engine is not marked ready because it imports, creates a score, or produces non-silent audio.
A candidate must accept the project's actual lyric and score representation, render a real sung
performance to a valid WAV, pass format/duration/signal checks, be auditioned for pronunciation,
melody, timing and artifacts, and pass the requested languages individually, including
mixed-language transitions.

The report currently marks every candidate as not automatically ready and says that no actual audio
has been tested by this repository. No speech TTS or synthetic tone may be substituted for singing.

## References

- [OpenUtau DiffSinger support](https://github.com/openutau/OpenUtau/wiki/DiffSinger-support)
- [OpenVPI DiffSinger](https://github.com/openvpi/DiffSinger)
- [SoulX-Singer](https://github.com/Soul-AILab/SoulX-Singer)
- [VocalRender](https://github.com/pymaster17/VocalRender)
- [YuE2 generation guide](https://github.com/multimodal-art-projection/YuE/blob/main/docs/generation.md)
- [TCSinger 2](https://github.com/AaronZ345/TCSinger2)
- [YingMusic-Singer-Plus](https://github.com/ASLP-lab/YingMusic-Singer-Plus)
- [TechSinger](https://github.com/gwx314/TechSinger)
- [FreeSVC](https://github.com/freds0/free-svc)
