# Vocal stem assembly

The project can now assemble a real vocal WAV rendered by an external singing engine.

## Workflow

1. Create a vocal brief with actual lyrics.
2. Export its editable OpenUtau score using `song-builder export-openutau`.
3. Open the `.ustx` file in OpenUtau, select a compatible licensed voicebank/phonemizer, inspect phonemes and timing, then export a WAV using OpenUtau's GUI.
4. Pass that rendered WAV to the build command:

```bash
song-builder build --brief examples/vocal_brief.json --output output/vocal-song --vocal-wav output/rendered-vocal.wav
```

For `song_type: "both"`, the output package includes:
- `vocal.wav`: original rendered vocal stem, copied without alteration
- `instrumental.wav`: generated instrumental stem
- `master.wav`: assembled stereo mix
- `master.mp3`: optional FFmpeg encode when FFmpeg is installed
- `arrangement.mid`, `arrangement.json`, `lyrics.txt`, and `metadata.json`

For `song_type: "vocal"`, the same vocal + backing mix is produced. The vocal stem is never replaced by speech TTS or a placeholder.

## Input contract and mixing behavior

- Vocal input must be uncompressed 16-bit PCM WAV, mono or stereo, at the same sample rate as the instrumental (44.1 kHz by default).
- Mono vocal is centered. A shorter vocal is zero-padded; a longer vocal is trimmed to the arrangement length. This does not perform time-stretching or automatic alignment.
- Default gains are vocal 0 dB and instrumental -5 dB. A global sample-peak safety gain prevents the output from exceeding -1 dBFS.
- The original vocal WAV is retained as a separate stem.

## Quality boundary

This is stem assembly and sample-peak protection, not commercial mastering. It does not claim LUFS or true-peak compliance and does not provide automatic pitch correction, timing alignment, EQ, de-essing, compression, reverb, or stereo enhancement. Review the mix in a DAW and use a proper mastering chain before commercial release.

The instrumental engine's default CPU renderer is still a synthesized preview. A licensed SoundFont/FluidSynth can improve the instrumental timbre, but the user must supply and license the SoundFont. Automatic AI singing synthesis is still a separate future milestone; OpenUtau rendering remains a user-operated GUI step.
