# Genre-aware groove profiles

The arrangement engine selects a deterministic rhythmic profile from the validated song genre. The profile controls normalized kick, snare, hi-hat, and bass positions within each bar. Normalized positions are multiplied by the actual quarter-note length of the bar, so the patterns remain inside the bar in 2/4, 3/4, 4/4, 6/8, and 12/8.

Supported profiles: pop, rock, hip-hop, rap, EDM, cinematic, lo-fi, ambient, Indian fusion, classical, folk, and R&B.

The intro/outro and bridge reduce rhythmic density or velocity. Chorus and final chorus increase groove velocity and pad energy. Ambient and classical profiles intentionally omit drum events rather than forcing a pop beat onto every genre.

These profiles are deterministic composition scaffolding. They do not guarantee genre authenticity, human performance feel, realistic acoustic instruments, or professional production. Review and edit the exported MIDI in a DAW, and use licensed instruments or SoundFonts for realistic timbres.
