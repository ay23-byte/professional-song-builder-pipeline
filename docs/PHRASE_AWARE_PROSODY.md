# Phrase-aware vocal prosody diagnostics

The alignment stage maps estimated syllables to the existing lead melody. This
phase adds a separate diagnostic report to help identify possible stress and
phrase-ending issues before rendering.

## Command

```powershell
song-builder analyze-prosody --alignment output/song/lyric_alignment.json --output output/song/prosody_report.json
```

The report identifies metrical positions (bar downbeat, quarter beat, half beat,
offbeat), flags explicitly annotated stressed syllables that land on weak positions, and flags very short final notes at lyric-line
boundaries.

## Important limitations

This is a diagnostic, not an automatic prosody optimizer. It does not alter the
MIDI, note pitches, durations, rests, or lyrics. Hindi lexical stress is not
guessed. Beat strength is only a metrical estimate and cannot judge syncopation
or musical feel. Native-speaker review and audition of an actual sung render
remain necessary.


## Meter-aware diagnostics

The report now carries the arrangement's time signature and classifies beat
positions using the supported meter (2/4, 3/4, 4/4, 6/8, or 12/8). In 6/8 and
12/8, it recognizes dotted-quarter compound-group pulses; in 3/4 and 4/4, it
also identifies the simplified secondary strong beat. This avoids applying a
fixed 4/4 bar grid to every song.

These labels remain metrical estimates, not a complete model of groove,
syncopation, or natural language prosody.
