# Phrase-aware vocal prosody diagnostics

The alignment stage maps estimated syllables to the existing lead melody. This
phase adds a separate diagnostic report to help identify possible stress and
phrase-ending issues before rendering.

## Command

```powershell
song-builder analyze-prosody --alignment output/song/lyric_alignment.json --output output/song/prosody_report.json
```

The report identifies metrical positions (bar downbeat, quarter beat, half beat,
offbeat), flags conservative possible English/Latin-Hindi first-syllable stress
collisions on weak positions, and flags very short final notes at lyric-line
boundaries.

## Important limitations

This is a diagnostic, not an automatic prosody optimizer. It does not alter the
MIDI, note pitches, durations, rests, or lyrics. Hindi lexical stress is not
guessed. Beat strength is only a metrical estimate and cannot judge syncopation
or musical feel. Native-speaker review and audition of an actual sung render
remain necessary.
