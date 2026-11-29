# Hindi and Hinglish vocal workflow

## What this change adds

Song briefs can declare Hindi, English, and Hinglish (Latin-script Hindi) with BCP-47 tags:
- `hi`: Hindi, normally written in Devanagari
- `en`: English
- `hi-Latn`: Hindi written in Latin script (Hinglish)

Devanagari lyric entries are detected as Hindi. For Latin-script lyrics, add explicit inline markers because the words alone cannot reliably distinguish Hinglish from English:

~~~text
{hi}दिल से मेरा {en}I will rise {hi-Latn}mera sapna
~~~

Markers apply to following lyric entries until another marker appears. They are metadata and are removed before entries are sent to the OpenUtau score. In note-aligned mode, put the marker directly on the relevant entry:

~~~text
{hi}दिल | {hi}से | {en}my | {hi-Latn}sapna | +
~~~

The vocal preflight report now includes `lyric_language_counts`. The external renderer JSON manifest includes `lyrics_analysis.entries`, where each entry has clean text, language, and detected script. A custom renderer can use this to select a language-aware phonemizer or pronunciation lexicon.

## Important pronunciation boundary

This is language identification and metadata plumbing, **not automatic Hindi phoneme generation**. Hindi and Hinglish voicebanks use different phoneme inventories and alias conventions. A renderer must explicitly implement the language tags and map Hindi/Latin Hindi to the exact phonemes or voicebank aliases it supports. Do not assume English ARPAsing can pronounce Devanagari or Hinglish correctly.

OpenUtau itself warns that voicebank compatibility is language- and bank-dependent; a phonemizer does not make an unsupported bank multilingual. OpenUtau currently supports only one phonemizer per track, so switching from a Hindi phonemizer to an English phonemizer inside the same track is not available. For Hinglish, use a voicebank with a single phonemizer that explicitly supports both languages, or use carefully prepared phoneme overrides / separate vocal tracks. This project's USTX exporter strips language markers from lyric text and reports language counts; it does not switch phonemizers or guarantee Hindi pronunciation. Inspect phonemes in the editor and audition every language switch before accepting a vocal.

## Singing-engine evaluation (why no model is auto-enabled yet)

- **SoulX-Singer** is a real score-/melody-conditioned singing model, but its published aligned-vocal data lists Mandarin, English, and Cantonese. Its inference workflow is not a ready-made Hindi/Hinglish lyrics-plus-MIDI CLI. No Hindi support or Intel Iris Xe/CPU compatibility is claimed.
- **OmniVoice singing fine-tune** exposes a `[singing]` prompt tag, but its model card describes the singing data as GTSinger English and the output as sung speech/nursery-style melodic vocals. The base model's multilingual speech support does not establish Hindi singing quality, note-accurate MIDI control, or a production song vocal. It is therefore not enabled as the default song renderer.
- **VoxGarden** is an experimental Apple-Silicon VST3 and describes its score-to-singing path as speech adapted into singing. It is not a Windows/Intel Iris Xe backend.

No candidate above has been proven to generate a professional, note-accurate Hindi/Hinglish song vocal on this project's target hardware. The project keeps the external renderer contract honest rather than silently substituting TTS or claiming unsupported language coverage.

## Current tested boundary

The repository tests validate language tagging, Devanagari detection, Hinglish code-switch segmentation, note alignment, and manifest metadata. They do not constitute an acoustic singing test. To claim end-to-end Hindi/Hinglish singing, a compatible model/voicebank must render an actual vocal WAV and pass a listening test for pronunciation, melody alignment, timing, and naturalness.


## User-authored pronunciation lexicon preflight

The repository also provides an exact, language-scoped pronunciation lexicon checker.
Copy `examples/pronunciation_lexicon.example.json`, then replace each placeholder with
the actual phoneme aliases supported by the singer/voicebank you selected. Run:

~~~bash
song-builder pronunciation-check \
  --brief examples/hindi_hinglish_vocal_brief.json \
  --lexicon my-pronunciation-lexicon.json
~~~

The JSON report shows each lyric entry, its language tag, the user-provided phoneme list,
and any missing mapping. Lookup is exact after Unicode NFC normalization and case folding;
there is no automatic transliteration, pronunciation guessing, or syllabification. The
`+` sustain token is excluded from lookup.

This deliberately does not write `phoneme_overrides` into USTX. OpenUtau override formats
and alias inventories are voicebank/phonemizer-specific, and an unverified generic mapping
could create a broken project or misleading pronunciation. Treat the report as a preparation
check, verify aliases in the installed bank, manually review phonemes in OpenUtau, render a
real WAV, and audition every language switch. A complete report is not proof of acoustic
pronunciation or singing quality.
