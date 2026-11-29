# Rendered vocal audio quality diagnostics

Run the technical signal check on a vocal exported from OpenUtau or another compatible renderer:

~~~bash
song-builder vocal-audio-check --wav output/rendered-vocal.wav
song-builder vocal-audio-check --wav output/rendered-vocal.wav --expected-duration 180
~~~

The command is offline and does not modify the WAV. It requires uncompressed PCM16 WAV with one or two channels. It reports sample rate, duration, peak and RMS level, clipped-sample ratio, per-channel DC offset, leading/trailing silence, ratio of silent 20 ms windows, and optional duration difference from the arrangement.

## Warnings

- `possible_digital_clipping`: more than 0.1% of samples approach full-scale digital limits.
- `significant_dc_offset`: a channel's mean offset exceeds 0.02 full scale.
- `long_leading_silence` / `long_trailing_silence`: more than 0.5 seconds below -60 dBFS at the start/end.
- `mostly_silent_windows`: more than 80% of 20 ms windows are below -60 dBFS.
- `vocal_duration_differs_from_arrangement`: duration differs by more than one second from the optional expected duration.

These thresholds are conservative diagnostics. Silence can be musically intentional; warnings are not automatically treated as build failures. Inspect the waveform and listen before deciding whether to trim or re-render.

## Pipeline integration

For builds that include a rendered vocal WAV, the same analysis is stored in `metadata.json` under `vocal_audio_quality`. The original vocal stem remains unchanged. The report is separate from mix/master metrics.

## What this does not verify

Signal metrics cannot establish that the audio is singing rather than speech, noise, or a tone. They do not score lyric intelligibility, language pronunciation, melody accuracy, pitch stability, rhythm, emotional delivery, or artistic quality. A human must audition the complete vocal, including code-switch transitions, before release.
