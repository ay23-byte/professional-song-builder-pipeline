# SoundFont preflight

Before building an instrumental, inspect the local FluidSynth/SoundFont prerequisites:

```powershell
song-builder soundfont-preflight --soundfont "C:\\Audio\\SoundFonts\\my-bank.sf2"
```

The `--soundfont` argument is optional. If omitted, the command checks
`SONG_BUILDER_SOUNDFONT`. It is read-only: it does not download or install FluidSynth,
change environment variables, modify the SoundFont, or render audio.

The current check recognizes the RIFF/SF2 container and confirms that a FluidSynth executable
can be located. SF3/Ogg banks are reported but are not accepted by this preflight because the
pipeline's current validation only recognizes SF2. The report distinguishes basic prerequisites
from a real render test: `render_test_performed` and `render_ready` remain false.

A valid container does not establish that the bank has the right instruments, that its presets
sound good, or that its license permits your intended use. After preflight, build a short test
song and listen to the actual `instrumental.wav`. The build metadata identifies whether the
renderer was `fluidsynth_soundfont` or the built-in `cpu_synth` preview.

This is a diagnostic gate, not a claim of professional instrument quality or commercial mastering.
