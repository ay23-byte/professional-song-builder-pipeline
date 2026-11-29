# Lyric-to-melody alignment

The alignment stage creates a transparent mapping between lyric syllable estimates
and the lead melody notes in `arrangement.json`. It supports Hindi Devanagari,
English, and Latin-script Hinglish markers (`{hi}`, `{en}`, `{hi-Latn}`).

## Standalone command

Generate or build the arrangement first, then run:

```powershell
song-builder align-lyrics --brief output/new-song/directed_brief.json --lyrics output/new-song/lyrics.txt --arrangement output/new-song/arrangement.json --output output/new-song/lyric_alignment.json
```

The report lists each lyric line, estimated syllable/akshara unit, language,
assigned MIDI pitch, beat, note duration, and any unassigned syllables. The
automatic build also writes this report when a vocal/both brief contains lyrics.

## Important limitations

This is a deterministic planning aid, not a trained prosody model or phonemizer.
English/Hinglish syllables use vowel-group heuristics; Devanagari uses an
approximate akshara segmentation. These can disagree with actual pronunciation,
especially for Hindi schwa deletion, conjuncts, borrowed words, and expressive
Hinglish. The first implementation maps one estimated syllable to one existing
melody note in line order. It does not infer word stress, tune melody to natural
speech, create melisma, alter MIDI, select a singer range, generate phonemes,
or render singing. Overflow is reported explicitly rather than silently
discarding words. Human prosody review and an actual singing render are still
needed to validate natural phrasing.
