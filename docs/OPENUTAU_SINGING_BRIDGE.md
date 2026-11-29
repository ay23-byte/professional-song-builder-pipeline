# OpenUtau singing-project bridge

This milestone exports an editable OpenUtau .ustx score from a vocal/both song brief.
It carries the requested tempo, key, melody notes, meter and supplied lyrics into a UTF-8 YAML 1.2
project. It supports two lyric mapping modes:

- "word" (default): preserves the legacy behavior of assigning whitespace-separated lyric tokens
  to consecutive melody notes.
- "note": lets the user explicitly align lyric entries to melody notes using | separators. Each
  entry maps to exactly one note. Use + as an explicit sustain/melisma entry. Any remaining melody
  notes after the supplied entries are also assigned +.

Neither mode performs automatic syllabification or phoneme alignment. This is a score-export bridge,
not automatic lyric writing or a headless singing renderer.

## Explicit note alignment

Add lyric_alignment set to "note" in the song brief:

~~~json
{
  "song_type": "vocal",
  "lyric_alignment": "note",
  "lyrics": "[Verse 1]\\nI | want | to | + | sing"
}
~~~

The | characters separate note entries. In this example, I, want, to, +, and sing are assigned
to the first five melody notes. + tells OpenUtau to extend the previous lyric over that note.
The exporter fills later unused melody notes with +. Do not put a trailing separator or consecutive
separators in the lyric string.

Use the preflight command to check the score:

~~~bash
song-builder vocal-preflight --brief examples/vocal_brief.json
~~~

The report checks lyric-entry capacity and flags manual alignment review. A successful preflight
means only that the score can be exported; it does not mean the singer/phonemizer is installed or
that a vocal WAV exists. In note mode, syllabify the lyric yourself and verify every note in
OpenUtau—the exporter does not infer syllable boundaries.

## Requirements

- Install OpenUtau separately: https://github.com/openutau/OpenUtau
- Install a voicebank/singer that you are permitted to use.
- Choose a phonemizer supported by that voicebank and target language.
- Provide actual lyrics in the song brief. The exporter does not invent placeholder words.
- Supply the exact singer ID and phonemizer available in your OpenUtau installation.

OpenUtau and its voicebanks are third-party components. Their licenses and voicebank usage
terms are separate from this project's MIT license. The project does not download models,
voicebanks or samples.

## Export a score

~~~bash
song-builder export-openutau --brief examples/vocal_brief.json --output output/vocal.ustx --singer-id "YOUR_SINGER_ID" --phonemizer "YOUR_PHONEMIZER"
~~~

Open the resulting .ustx file in OpenUtau, verify the singer and phonemizer, inspect the
lyric-to-note alignment, then use File > Export Audio > Mixdown To Wav File to render the
vocal WAV. OpenUtau supports .ustx projects and GUI WAV export. This desktop render step is
manual in this milestone; the project does not assume an unofficial or experimental headless
CLI command is installed.

## Language limitations

OpenUtau has language-specific phonemizers and voicebank compatibility varies. This bridge
preserves Unicode lyrics but cannot guarantee Hindi/Hinglish pronunciation: choose a voicebank
and phonemizer that explicitly support the target language, and inspect generated phonemes in
OpenUtau before rendering. A mixed-language lyric may require multiple tracks/phonemizers or
manual phonetic overrides. The score exporter supports all arrangement meters implemented by
the project: 2/4, 3/4, 4/4, 6/8 and 12/8.

## Scope boundary

The output status is openutau_project_exported_not_rendered. This milestone does not synthesize
a vocal WAV or complete a paired both master automatically. Automatic singing must not be
claimed until a backend is validated with a real, licensed voicebank, supported language and
actual generated audio.
