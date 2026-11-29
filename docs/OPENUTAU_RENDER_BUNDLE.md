# OpenUtau render handoff bundle

The project can prepare all score and reference assets needed for a local OpenUtau singing render.
This is a packaging step; it does not install OpenUtau or voicebanks and does not synthesize audio.

## Single-language project

~~~bash
song-builder prepare-openutau \
  --brief examples/vocal_brief.json \
  --output output/openutau-session \
  --singer-id YOUR_SINGER_ID \
  --phonemizer YOUR_PHONEMIZER
~~~

## Hindi / English / Hinglish project

Each language needs its own locally installed singer and phonemizer:

~~~bash
song-builder prepare-openutau \
  --brief examples/hindi_hinglish_vocal_brief.json \
  --output output/openutau-session \
  --language-singer hi=YOUR_HINDI_SINGER_ID \
  --language-phonemizer hi=YOUR_HINDI_PHONEMIZER \
  --language-singer en=YOUR_ENGLISH_SINGER_ID \
  --language-phonemizer en=YOUR_ENGLISH_PHONEMIZER \
  --language-singer hi-Latn=YOUR_HINGLISH_SINGER_ID \
  --language-phonemizer hi-Latn=YOUR_HINGLISH_PHONEMIZER
~~~

Optionally pass `--lexicon path/to/pronunciation_lexicon.json` to include exact word coverage in
the manifest. The lexicon remains a review report; it is not automatically injected into USTX.

## Bundle contents

- `song.ustx`: OpenUtau vocal score, with one track per language.
- `arrangement.mid`: reference MIDI arrangement.
- `arrangement.json`: tempo, sections, notes and beat positions.
- `lyrics.txt`: original lyrics and language markers.
- `render-manifest.json`: language-to-singer/phonemizer mapping, expected duration and WAV requirements.
- `RENDER_CHECKLIST.md`: practical checks before and after rendering.

Open `song.ustx` in OpenUtau, verify every track's voicebank and phonemizer, inspect phonemes,
audition a short phrase from each language, then render the complete vocal as 44.1 kHz PCM16 WAV.
Use `song-builder vocal-audio-check` to inspect the result and `song-builder build --vocal-wav`
to assemble the real vocal with the instrumental.

## Limitations

- A configured singer ID is only metadata; it does not prove the voicebank is installed or licensed.
- This bundle does not download voicebanks, train models, or launch OpenUtau.
- Hindi and Hinglish phonemization remain dependent on compatible voicebanks and phonemizers.
- The MIDI is a reference asset; it is not itself a sung vocal.
- A WAV passing signal checks is not proof of intelligible singing. Listen to the full render.


## Combine separate language WAV exports

If OpenUtau exports each language track as a separate WAV, combine those files using the manifest.
Supply one WAV for every language listed in `render-manifest.json`:

```bash
song-builder mix-openutau-tracks \
  --manifest output/openutau-session/render-manifest.json \
  --track-wav hi=output/openutau-session/Export/Hindi.wav \
  --track-wav en=output/openutau-session/Export/English.wav \
  --track-wav hi-Latn=output/openutau-session/Export/Hinglish.wav \
  --output output/openutau-session/vocals-combined.wav
```

The mixer aligns files at time zero, pads shorter tracks, requires a common sample rate, and
applies only peak-safety gain to the sum. It does not infer track offsets, correct timing, or
verify singing/pronunciation. Inspect and audition the combined vocal, then pass it to
`song-builder build --vocal-wav`.
