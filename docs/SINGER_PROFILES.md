# Singer profiles and voice selection

This feature gives the user an explicit, reproducible way to select installed singers
and language-specific phonemizers. The registry is user-authored: the repository does
not download, bundle, endorse, or license voicebanks.

## 1. Create your registry

Copy `examples/singer_profiles.example.json` to a private local file such as
`singer_profiles.json`. Replace every placeholder with the exact singer ID,
phonemizer name and voicebank path from your OpenUtau installation. Record the
voicebank's real license and source. Do not assume a voicebank is free for commercial
use just because OpenUtau is free.

Each profile has:
- A stable profile ID and display name.
- An engine type (`openutau-diffsinger` for this OpenUtau integration).
- One explicit track for each supported BCP-47 language tag.
- The exact OpenUtau singer ID and phonemizer for that language.
- A local voicebank path and license details.

Hindi (`hi`), English (`en`) and Hinglish (`hi-Latn`) are distinct entries.
A profile must define every requested language exactly; the tool does not guess
that an English phonemizer can pronounce Hinglish or Hindi.

## 2. Inspect profiles and language coverage

```powershell
song-builder singer-profiles --registry singer_profiles.json
song-builder singer-profiles --registry singer_profiles.json --brief examples/hindi_hinglish_vocal_brief.json
song-builder singer-profiles --registry singer_profiles.json --brief examples/hindi_hinglish_vocal_brief.json --profile my-multilingual-singer --check-voicebank-paths
```

The path check only confirms that configured paths exist. It does not load the model,
verify a vocoder, validate the license, or prove language/pronunciation support.

## 3. Select a singer profile when preparing OpenUtau

```powershell
song-builder prepare-openutau --brief examples/hindi_hinglish_vocal_brief.json --output output/openutau-session --singer-registry singer_profiles.json --singer-profile my-multilingual-singer --check-voicebank-paths
```

The chosen profile's per-language singer IDs and phonemizers are applied to the
OpenUtau score and recorded in `render-manifest.json`. Conflicting manual
`--language-singer` or `--language-phonemizer` values are rejected rather than
silently overriding your chosen profile.

## Important limitations

This is voice selection and configuration management, not a singing model or render
engine. The profile must point to real, locally installed voicebanks. A path existing
on disk is not proof that OpenUtau loads the bank or that it sings the requested
language. Render a short sample in OpenUtau and audition it for pronunciation,
melody, timing, artifacts and actual singing. The current integration still uses the
OpenUtau desktop workflow; no automatic GitHub Actions render is claimed.
