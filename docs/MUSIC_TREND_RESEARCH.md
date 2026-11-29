# Music trend research

The `research-music` command fetches a current public Apple Music RSS chart snapshot
(default: India, top 25), then asks Gemini or Groq to compare the supplied metadata
against a song brief and create an original creative direction.

~~~powershell
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/music_research_report.json
song-builder research-music --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/music_research_report.json --country us --limit 50 --provider groq
~~~

The default `auto` provider selects Gemini when `GEMINI_API_KEY` is set, otherwise
Groq when `GROQ_API_KEY` is set. It does not retry or silently change provider after
quota, authentication, or network errors. Public chart retrieval uses Apple's RSS feed;
no Spotify subscription, paid search API, audio download, or lyrics scraping is used.

## What it can and cannot compare

The public chart feed provides rank, title, artist, album, release date, genre labels
and a link. It does not provide audio, lyrics, melody, BPM, vocal performance or
arrangement. Therefore the report separates observable chart metadata from cautious
genre hypotheses and explicitly marks lyric/storytelling analysis as insufficient
unless you provide additional reference notes.

You can create a UTF-8 text file with your own notes about songs you have listened to
or descriptions you are permitted to use, then supply it with `--reference-notes`.
The model uses those notes as context but must not reproduce, translate, or closely
imitate lyrics, hooks, melodies, or a named artist's distinctive style.

The output JSON includes the chart snapshot, source links, retrieval timestamp,
provider/model, evidence limitations, originality guardrails and recommended
creative direction. A chart snapshot is not a complete market survey or proof of
long-term popularity. AI analysis is advisory and should be reviewed before lyrics
are generated.


## Feed research into the lyric writer

After producing the report, pass it to `generate-lyrics` with `--research-report`, or run both
stages together using `research-and-write`:

```powershell
song-builder research-and-write --brief examples/hindi_hinglish_vocal_brief.json --output output/new-song/lyrics.txt --provider auto
```

The integration validates the report schema and forwards only its aggregate analysis and
originality guidance—not raw reference song or artist names—to the lyric prompt. The generated
lyric sidecar records which research snapshot informed the draft. This is research-guided
original songwriting, not artist imitation or a claim that the pipeline listened to chart audio.
See [Research-led songwriting](RESEARCH_DRIVEN_SONGWRITING.md).
