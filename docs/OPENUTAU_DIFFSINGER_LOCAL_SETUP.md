# OpenUtau + DiffSinger local setup and render gate

This guide is a cautious CPU-first route for testing a real singing render. It does not install third-party software or download a voicebank automatically. Check every voicebank, model, and vocoder license before use, especially for commercial songs.

## 1. Install OpenUtau on Windows

1. Download the Windows x64 build from the official [OpenUtau releases](https://github.com/openutau/OpenUtau/releases).
2. Use the installer or portable ZIP. For portable mode, extract to a normal writable folder; do not put it under Program Files.
3. Current OpenUtau install guidance says releases from 0.1.549 require the .NET 8 runtime. Install the runtime if OpenUtau reports it missing.
4. Open OpenUtau once so it can initialize its folders.
5. For newer DiffSinger voicebanks, enable Beta in Preferences if the voicebank requires features not in stable.

The install guide documents the default Windows x64 package, portable layout, voicebank installation, and runtime requirement. See [official install instructions](https://github.com/openutau/OpenUtau/wiki/Install).

## 2. Install a compatible DiffSinger singer and vocoder

1. Choose a DiffSinger singer whose author documents the language(s), phonemizer, OpenUtau version, and inference requirements you need.
2. Read its license and usage restrictions before downloading or publishing songs.
3. Follow that singer's installation guide. OpenUtau's DiffSinger support page instructs users to import the required NSF-HiFiGAN vocoder by dragging it into OpenUtau.
4. Install the singer through Tools > Install Singer... or configure its documented singer path.
5. Open Tools > Singers and confirm the singer appears. A folder existing on disk is not enough.

Official [DiffSinger support instructions](https://github.com/openutau/OpenUtau/wiki/DiffSinger-support) state that OpenUtau renders on CPU by default. DirectML is an optional acceleration path for supported discrete graphics cards on Windows; do not assume Intel Iris Xe is supported or faster. Start with CPU rendering on Iris Xe and a very short score.

## 3. Run the repository's read-only preflight

After installing OpenUtau and the singer, run:

~~~powershell
song-builder openutau-preflight
~~~

If automatic discovery misses a portable install or custom singer directory, supply exact paths:

~~~powershell
song-builder openutau-preflight --app-path "D:\\Apps\\OpenUtau\\OpenUtau.exe" --singers-dir "D:\\Apps\\OpenUtau\\Singers"
~~~

This command only inventories likely installation paths and basic singer marker files. It does not launch OpenUtau, inspect model weights deeply, prove the vocoder loads, or determine the singer's supported language. ready_to_render intentionally remains false until an actual render is completed and auditioned.

## 4. Create and render a very short test

Start with a short English test using a singer that explicitly documents English support:

~~~powershell
song-builder vocal-preflight --brief examples/vocal_brief.json
song-builder prepare-openutau --brief examples/vocal_brief.json --output output/openutau-test --singer-id "YOUR_SINGER_ID" --phonemizer "YOUR_PHONEMIZER"
~~~

Open the generated USTX in OpenUtau. Check the selected singer, phonemizer, every generated phoneme, and note alignment. Use OpenUtau's GUI File > Export Audio > Mixdown To Wav File to render a WAV. Do not use an unverified headless command or assume the project can export audio unattended.

Then validate and assemble the actual render:

~~~powershell
song-builder vocal-audio-check --wav output/rendered-vocal.wav
song-builder build --brief examples/vocal_brief.json --output output/test-song --vocal-wav output/rendered-vocal.wav
~~~

The signal check can find silence, clipping and basic format problems. It cannot prove that the file is singing. Listen to the WAV and confirm intelligible lyrics, correct melody, timing, stable voice, and absence of artifacts before treating it as a successful test.

## 5. Hindi, English and Hinglish acceptance tests

Do not treat a generic DiffSinger installation as multilingual. Test each language with a singer and phonemizer that explicitly documents that language:

- English: use an English-capable singer/phonemizer and audition consonants and word boundaries.
- Hindi Devanagari (hi): require documented Devanagari/Hindi phoneme coverage. A Unicode score export alone does not establish support.
- Hinglish (hi-Latn): require a phonemizer that maps Latin-script Hindi to Hindi pronunciation. An English ARPABET phonemizer is not automatically Hinglish-capable.
- Code-switching: render language tracks separately if necessary, inspect their note timing, and combine only after each track has been auditioned.

For each language, retain the exact voicebank name/version, phonemizer, vocoder, OpenUtau version, source/license, test lyrics, rendered WAV, and listening notes. Never publish a language as supported until a real sample has passed review.

## Known limits

- This is a manual GUI render workflow, not automated GitHub Actions singing synthesis.
- CPU rendering may be slow; no speed guarantee is made for 16 GB RAM / Intel Iris Xe.
- A detected singer folder or DiffSinger marker is only an inventory hint, not proof of a working model.
- No Hindi/Hinglish voicebank is bundled or endorsed by this repository.
- No voicebank/model is downloaded by this command; zero-paid-API does not mean every third-party voicebank is free for commercial use.
