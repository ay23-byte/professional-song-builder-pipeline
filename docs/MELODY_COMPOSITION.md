# Phrase-aware melody composition

The arrangement engine now builds a more intentional lead line from the selected song brief.

## What it does

- Selects a four-bar melodic contour from the requested mood.
- Repeats the contour shape as a recognizable motif while adapting its notes to each bar's harmony.
- Targets chord tones on strong beats.
- Uses scale-step passing tones on weaker beats.
- Raises the chorus and final chorus by an octave to create a clear energy lift.
- Thins the intro, outro, and bridge so the song form has more contrast.
- Stores phrase position, motif position, harmonic role, and the composition-engine version in
  `arrangement.json`.

The progression is still selected by the existing mood-based progression table. The melody is
procedurally generated and deterministic: the same brief produces the same arrangement. This is
not a trained composition model, a human composer, or a claim of genre-authentic performance.
The MIDI and arrangement JSON remain editable.

## Musical constraints

The melody uses the brief's key and major/minor scale choice, respects the selected meter, and
uses chord degrees derived from the current bar's triad. The first note of each bar is a chord tone.
Passing tones provide movement between harmonic targets. OpenUtau exports continue to consume the
same note positions and pitches; additional arrangement metadata is ignored by the score exporter.

## Validation

Tests cover every supported mood, chord-tone downbeats, phrase/motif metadata, non-empty note
durations, deterministic output, and a higher average pitch in chorus sections than in verses.

## Limitations and next improvements

This stage does not yet generate sung phrasing from lyric syllable stress, adapt the harmony from
the research report, perform voice-leading optimization across chords, create expressive
ornamentation, or audition its MIDI through a realistic instrument bank. It produces a stronger
editable composition draft, not a finished professional recording.
