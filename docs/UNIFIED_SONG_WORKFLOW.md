# Unified song creation workflow

The `song-builder create-song` command connects the existing stages into one
research-led workflow:

1. Fetch a current public chart snapshot and create an evidence-bounded research report.
2. Select an original genre, mood, tempo, key, meter and arrangement concept.
3. Generate structured original Hindi, English or Hinglish lyrics for vocal songs.
4. Compose the arrangement and align lyric syllable estimates to melody notes.
5. Either build an instrumental package, invoke a configured real singing renderer,
   or prepare an OpenUtau singer-profile handoff.

## Example: vocal song with a selected OpenUtau singer

```powershell
song-builder create-song --brief examples/hindi_hinglish_vocal_brief.json --output output/nayi-subah --provider auto --singer-registry singer_profiles.json --singer-profile my-multilingual-singer --check-voicebank-paths
```

This creates research, direction, lyrics, arrangement, MIDI, alignment and prosody
reports, plus an OpenUtau render bundle. The bundle is a score handoff, not a
rendered vocal. OpenUtau must still produce a real vocal WAV before a finished
vocal master can be assembled.

## Example: use a configured external singing renderer

```powershell
song-builder create-song --brief examples/hindi_hinglish_vocal_brief.json --output output/nayi-subah --provider auto --singing-renderer "python tools/my_singing_renderer.py --manifest {manifest} --output {output}"
```

The adapter validates the resulting WAV's PCM format and non-silence, then the
existing build pipeline mixes and masters it. Signal checks cannot prove that the
file contains singing, correct pronunciation or a good performance; listening
review remains required.

## Example: instrumental

```powershell
song-builder create-song --brief examples/song_brief.json --output output/instrumental --provider auto
```

Instrumental briefs skip lyric generation and create the instrumental package.

## Provider and cost behavior

`auto` selects Gemini when `GEMINI_API_KEY` exists, otherwise Groq when
`GROQ_API_KEY` exists. Research and direction require one of these supported
cloud APIs. Availability and free quotas are controlled by the provider and can
change; the command does not guarantee unlimited free usage or silently switch
providers after a quota/authentication failure.

## Honest completion states

- `instrumental_song_built`: instrumental WAV/master package created.
- `song_package_built_listening_review_required`: external renderer returned a
  structurally valid vocal WAV and the package was assembled; singing quality
  still requires listening.
- `vocal_project_prepared_waiting_for_real_singing_render`: OpenUtau score and
  handoff assets prepared, but no singing WAV/master exists yet.
- `lyrics_and_arrangement_ready_singing_renderer_required`: lyrics and
  arrangement prepared, but no singer/renderer is configured.

The workflow never treats TTS, a tone, or a placeholder as singing, and never
reports an unfinished vocal project as a completed song.
