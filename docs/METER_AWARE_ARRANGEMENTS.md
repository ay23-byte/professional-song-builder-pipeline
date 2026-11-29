# Meter-aware arrangements

The composition engine uses quarter-note beat positions internally and converts each supported time signature into the correct number of quarter-note beats per bar:

| Meter | Quarter-note beats per bar |
|---|---:|
| 2/4 | 2 |
| 3/4 | 3 |
| 4/4 | 4 |
| 6/8 | 3 |
| 12/8 | 6 |

Requested duration is rounded up to a complete bar. The exact rendered duration is therefore reported in the arrangement metadata and can be slightly longer than the requested duration.

The MIDI type-1 export writes both tempo and time-signature meta events. The OpenUtau USTX export writes the same numerator/denominator and computes the voice-part duration in quarter-note ticks, so the exported vocal score and backing arrangement share the same bar grid.

Drum events use a half-quarter-note (eighth-note) subdivision. Bass roots/fifths and chord pads are placed relative to each bar's actual length. This is a deterministic arrangement foundation, not a claim of human-level composition or a finished genre-specific performance. Listen to and edit the MIDI in a DAW before release.
