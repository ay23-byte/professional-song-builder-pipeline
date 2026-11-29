# Instrumental rendering

The default instrumental build is offline and uses NumPy plus the project's deterministic CPU
synthesizer. It creates a stereo 44.1 kHz, 16-bit WAV, a multi-track MIDI arrangement, JSON
arrangement/metadata, and an instrumental marker file. If FFmpeg is installed, an MP3 copy is
also created.

The renderer layers lead, bass, pad and percussion parts over a named song form (intro, verse,
chorus, bridge, final chorus and outro). The arrangement is editable in a DAW through the
exported multi-track MIDI.\n\nIf FluidSynth is installed and `SONG_BUILDER_SOUNDFONT` points to a compatible SoundFont file that you are\nlicensed to use, the pipeline renders through that SoundFont. Otherwise it uses the built-in\nCPU synthesizer. The project does not download or bundle third-party SoundFonts. Run\n`song-builder soundfont-preflight` to inspect basic SF2/FluidSynth prerequisites before a build;\nsee [the preflight guide](SOUNDFONT_PREFLIGHT.md).

## Important quality boundary

This stage is a synthesized instrumental preview, not a recording of real instruments, a
SoundFont performance, or LUFS-certified commercial mastering. The renderer applies basic
peak protection and reports sample peak/RMS measurements. A later production stage can add
a user-supplied, properly licensed SoundFont/FluidSynth backend and a more complete mastering
chain. No copyrighted samples or SoundFonts are bundled.

Vocal and paired vocal/instrumental jobs are rejected by the build command until an actual
singing backend is integrated; speech TTS and instrumental audio are never substituted for
singing.
