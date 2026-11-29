# Singing engine evaluation and hardware fit

This repository must not report a singing engine as integrated merely because its Python
package imports or it can write a non-silent WAV. An engine is production-ready only after
it accepts this project's score and lyrics, renders actual sung vocals, passes WAV checks,
and a human auditions the result for pronunciation, melody, timing, and artifacts.

## Current candidate matrix

| Candidate | Lyrics/score input | Published language scope | Hardware / integration fit | Decision |
|---|---|---|---|---|
| OpenUtau + DiffSinger | OpenUtau USTX score plus a compatible voicebank | Voicebank and phonemizer dependent | OpenUtau documents CPU rendering; current documented workflow is desktop GUI | Best local CPU candidate to investigate, but not automated or Hindi/Hinglish verified |
| SoulX-Singer | Score/MIDI-conditioned synthesis after prompt/target metadata preparation | Mandarin, English, Cantonese | Official example defaults to CUDA; preprocessing and alignment required | Not a fit for Hindi/Hinglish or assumed Iris Xe execution |
| VocalRender | Interleaved lyrics, pitches, note values, BPM, plus singing reference | Released checkpoints primarily target Mandarin | CUDA required by official demo; about 9.5 GB per checkpoint | Not a fit for current hardware/language target |

## What PR #12 adds

- `song-builder singing-engines` prints the evidence-based candidate matrix.
- `song-builder singing-engines --brief examples/vocal_brief.json` evaluates the requested language tags.
- The report clearly separates published model capabilities from actual installation, successful rendering, and listening verification.
- The command intentionally reports no automatic singing engine as ready until a real backend is integrated and auditioned.

## Local DiffSinger path to verify next

1. Install OpenUtau on Windows.
2. Install a DiffSinger-compatible voicebank and its required vocoder/phonemizer from a source whose license permits your intended use.
3. Open a project exported by `song-builder export-openutau`.
4. Verify every lyric phoneme, especially Hindi/Hinglish words, and render a short vocal WAV from OpenUtau.
5. Listen for intelligibility, pitch tracking, timing, consonants, and artifacts.
6. Only after that succeeds should a headless renderer integration be attempted. The official OpenUtau documentation describes desktop audio export; this project does not depend on an unverified third-party headless fork.

## References

- [OpenUtau DiffSinger support](https://github.com/openutau/OpenUtau/wiki/DiffSinger-support)
- [OpenUtau audio export](https://github.com/openutau/OpenUtau/wiki/Getting-Started)
- [SoulX-Singer official repository](https://github.com/Soul-AILab/SoulX-Singer)
- [VocalRender official repository](https://github.com/pymaster17/VocalRender)

## Honest status

This milestone is a capability and fail-fast layer, not a singing model. It does not
generate vocals by itself, silently fall back to speech TTS, or mark an engine as
working without an actual sung WAV and listening review. The external renderer adapter
from PR #11 remains available for future verified backends.
