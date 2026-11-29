# Final loudness mastering

The final master is processed with FFmpeg's `loudnorm` filter when FFmpeg is installed.

Default targets:
- Integrated loudness: -14 LUFS
- True-peak ceiling: -1 dBTP
- Loudness range: 11 LU

The implementation performs two passes. The first measures integrated loudness, true peak, loudness range, threshold and target offset. The second supplies those measured values to FFmpeg and writes a 44.1 kHz, 16-bit PCM WAV. The report stores target values and FFmpeg's measured input/output loudness fields in `metadata.json`.

Both instrumental-only masters and vocal/instrumental premixes use the same final stage. The original `instrumental.wav` and `vocal.wav` stems remain untouched. A temporary premaster is removed after successful mastering.

If FFmpeg is unavailable, the premaster is copied to `master.wav` unchanged. The report uses status `bypassed_ffmpeg_unavailable`; it does not claim loudness or true-peak compliance.

This is loudness management and peak control, not a complete creative mastering chain. It does not automatically provide genre-aware EQ, de-essing, multiband compression, stereo widening, clipping repair, vocal tuning, or timing alignment. Always audition the output and perform a final DAW review before commercial release.
