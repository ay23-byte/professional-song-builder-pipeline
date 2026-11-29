import json
import wave

import pytest
from ruamel.yaml import YAML

from song_builder.brief import SongBrief
from song_builder.composition import make_arrangement, write_midi
from song_builder.openutau import export_ustx, make_ustx_project
from song_builder.pipeline import build_song


def test_invalid_tempo_rejected():
    with pytest.raises(ValueError, match="bpm"):
        SongBrief(title="Test", bpm=20).validate()


def test_midi_header_and_multitrack(tmp_path):
    path = tmp_path / "test.mid"
    write_midi(make_arrangement(SongBrief(title="Test", duration_seconds=60)), path)
    raw = path.read_bytes()
    assert raw.startswith(b"MThd")
    assert int.from_bytes(raw[10:12], "big") >= 4


def test_arrangement_contains_sections_and_parts():
    arrangement = make_arrangement(SongBrief(title="Test", duration_seconds=120))
    assert {section["name"] for section in arrangement["sections"]} >= {"intro", "verse", "chorus"}
    assert {"lead", "bass", "pad", "drums"} == set(arrangement["tracks"])
    assert arrangement["duration_seconds"] >= 120


def test_build_package_renders_stereo_full_length_instrumental(tmp_path):
    output = tmp_path / "out"
    result = build_song(SongBrief(title="Test", duration_seconds=60), output)
    assert "arrangement.mid" in result["files"]
    assert "instrumental.wav" in result["files"]
    with wave.open(str(output / "instrumental.wav"), "rb") as audio:
        assert audio.getnchannels() == 2
        assert audio.getframerate() == 44100
        assert audio.getnframes() > 0
        assert abs(audio.getnframes() / audio.getframerate() - result["duration_seconds"]) < 0.01
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["production_status"] == "synthesized_instrumental_preview"
    assert metadata["audio_render"]["peak_dbfs"] <= -0.9
    assert metadata["audio_render"]["renderer"] in {"cpu_synth", "fluidsynth_soundfont"}


@pytest.mark.parametrize("song_type", ["vocal", "instrumental", "both"])
def test_song_type_contract(song_type):
    brief = SongBrief(title="Contract test", song_type=song_type)
    brief.validate()
    assert brief.song_type == song_type


def test_multilingual_code_switching_contract():
    brief = SongBrief(
        title="Dil Se", song_type="vocal", language="multilingual",
        languages=("hi", "en", "hi-Latn"), code_switching=True, lyrics_mode="generate",
    )
    brief.validate()
    assert brief.effective_languages == ("hi", "en", "hi-Latn")


def test_legacy_language_brief_is_normalized():
    brief = SongBrief(title="Legacy", language="Hinglish")
    assert brief.effective_languages == ("hi-Latn",)


def test_invalid_language_tag_rejected():
    with pytest.raises(ValueError, match="BCP-47"):
        SongBrief(title="Bad language", languages=("not a language",)).validate()


def test_full_song_duration_range():
    SongBrief(title="Full song", duration_seconds=360).validate()
    with pytest.raises(ValueError, match="60..600"):
        SongBrief(title="Too short", duration_seconds=30).validate()


def test_vocal_job_cannot_claim_instrumental_lyrics_mode():
    with pytest.raises(ValueError, match="lyrics_mode"):
        SongBrief(title="Bad mode", song_type="both", lyrics_mode="instrumental").validate()


@pytest.mark.parametrize("song_type", ["vocal", "both"])
def test_vocal_build_fails_honestly_until_singing_backend_exists(song_type, tmp_path):
    brief = SongBrief(title="No fake vocals", song_type=song_type, lyrics_mode="generate")
    with pytest.raises(ValueError, match="real rendered vocal WAV"):
        build_song(brief, tmp_path / "out")


def test_openutau_export_contains_score_and_real_lyrics(tmp_path):
    brief = SongBrief(
        title="Rise Again", song_type="vocal", lyrics_mode="provided",
        lyrics="[Verse 1]\nThe night is long but lights remain\n[Chorus]\nI rise again",
        duration_seconds=60,
    )
    result = export_ustx(brief, tmp_path / "rise.ustx", "Singer.Test", "English ARPAsing")
    assert result["production_status"] == "openutau_project_exported_not_rendered"
    project = YAML(typ="safe").load((tmp_path / "rise.ustx").read_text(encoding="utf-8"))
    assert project["ustx_version"] == "0.9"
    assert project["tracks"][0]["singer"] == "Singer.Test"
    notes = project["voice_parts"][0]["notes"]
    assert notes[0]["lyric"] == "The"
    assert notes[1]["lyric"] == "night"
    assert all(note["tone"] >= 0 for note in notes)


def test_openutau_requires_singer_phonemizer_and_lyrics():
    brief = SongBrief(title="No lyrics", song_type="vocal")
    with pytest.raises(ValueError, match="supplied lyrics"):
        make_ustx_project(brief, "Singer.Test", "English ARPAsing")
    brief = SongBrief(title="Has lyrics", song_type="vocal", lyrics="hello world")
    with pytest.raises(ValueError, match="singer_id"):
        make_ustx_project(brief, " ", "English ARPAsing")
    with pytest.raises(ValueError, match="phonemizer"):
        make_ustx_project(brief, "Singer.Test", " ")


def test_openutau_rejects_instrumental_brief():
    with pytest.raises(ValueError, match="song_type"):
        make_ustx_project(SongBrief(title="Instrumental"), "Singer.Test", "English ARPAsing")



def _write_test_vocal(path, sample_rate=44100, seconds=1.0, channels=1):
    import numpy as np

    frames = int(sample_rate * seconds)
    t = np.arange(frames) / sample_rate
    mono = (0.2 * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2")
    samples = np.column_stack([mono, mono]) if channels == 2 else mono
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples.tobytes())


@pytest.mark.parametrize("song_type", ["vocal", "both"])
def test_build_assembles_real_vocal_and_preserves_stems(song_type, tmp_path):
    vocal = tmp_path / "rendered_vocal.wav"
    _write_test_vocal(vocal, seconds=2.0)
    brief = SongBrief(
        title="Vocal assembly", song_type=song_type, lyrics_mode="provided",
        lyrics="A real sung line", duration_seconds=60,
    )
    output = tmp_path / "package"
    result = build_song(brief, output, vocal_wav=vocal)
    assert result["production_status"] == "assembled_with_user_rendered_vocal"
    assert {"instrumental.wav", "vocal.wav", "master.wav", "metadata.json"} <= set(result["files"])
    assert (output / "vocal.wav").read_bytes() == vocal.read_bytes()
    with wave.open(str(output / "master.wav"), "rb") as master:
        assert master.getnchannels() == 2
        assert master.getframerate() == 44100
        assert master.getnframes() > 0
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["vocal_mix"]["renderer"] == "external_vocal_wav_mix"
    assert metadata["vocal_audio_quality"]["status"] == "signal_diagnostics_completed"
    assert metadata["vocal_audio_quality"]["singing_content_verified"] is False
    assert metadata["mastering"]["status"] in {"mastered", "bypassed_ffmpeg_unavailable"}
    assert metadata["production_status"] == "assembled_with_user_rendered_vocal"


def test_vocal_wav_rejected_for_instrumental_song(tmp_path):
    vocal = tmp_path / "vocal.wav"
    _write_test_vocal(vocal)
    with pytest.raises(ValueError, match="cannot be supplied"):
        build_song(SongBrief(title="Instrumental"), tmp_path / "out", vocal_wav=vocal)


def test_vocal_sample_rate_mismatch_is_actionable(tmp_path):
    from song_builder.mixing import assemble_vocal_mix

    instrumental = tmp_path / "instrumental.wav"
    vocal = tmp_path / "vocal.wav"
    _write_test_vocal(instrumental, sample_rate=44100)
    _write_test_vocal(vocal, sample_rate=48000)
    with pytest.raises(ValueError, match="sample-rate mismatch"):
        assemble_vocal_mix(instrumental, vocal, tmp_path / "master.wav")


@pytest.mark.parametrize(
    ("meter", "quarter_beats"),
    [("2/4", 2.0), ("3/4", 3.0), ("4/4", 4.0), ("6/8", 3.0), ("12/8", 6.0)],
)
def test_arrangement_duration_and_bar_positions_follow_meter(meter, quarter_beats):
    brief = SongBrief(title=f"Meter {meter}", duration_seconds=120, time_signature=meter)
    arrangement = make_arrangement(brief)
    assert arrangement["time_signature"] == meter
    assert arrangement["quarter_beats_per_bar"] == quarter_beats
    assert arrangement["duration_seconds"] >= 120
    assert arrangement["duration_seconds"] - 60 * arrangement["bars"] * quarter_beats / brief.bpm < 1e-9
    assert arrangement["chords"][1]["beat"] == quarter_beats


@pytest.mark.parametrize(("meter", "meta_bytes"), [
    ("2/4", bytes([0xFF, 0x58, 0x04, 2, 2, 24, 8])),
    ("3/4", bytes([0xFF, 0x58, 0x04, 3, 2, 24, 8])),
    ("4/4", bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8])),
    ("6/8", bytes([0xFF, 0x58, 0x04, 6, 3, 24, 8])),
    ("12/8", bytes([0xFF, 0x58, 0x04, 12, 3, 24, 8])),
])
def test_midi_contains_matching_time_signature(meter, meta_bytes, tmp_path):
    path = tmp_path / "meter.mid"
    arrangement = make_arrangement(SongBrief(title="Meter MIDI", time_signature=meter))
    write_midi(arrangement, path)
    assert meta_bytes in path.read_bytes()


@pytest.mark.parametrize(("meter", "numerator", "denominator"), [
    ("2/4", 2, 4), ("3/4", 3, 4), ("4/4", 4, 4),
    ("6/8", 6, 8), ("12/8", 12, 8),
])
def test_openutau_exports_matching_meter_and_duration(meter, numerator, denominator, tmp_path):
    brief = SongBrief(
        title="Meter vocal", song_type="vocal", lyrics="Hello world",
        duration_seconds=60, time_signature=meter,
    )
    project = make_ustx_project(brief, "Singer.Test", "English ARPAsing")
    signature = project["time_signatures"][0]
    assert signature["beat_per_bar"] == numerator
    assert signature["beat_unit"] == denominator
    arrangement = make_arrangement(brief)
    expected_ticks = round(arrangement["bars"] * arrangement["quarter_beats_per_bar"] * 480)
    assert project["voice_parts"][0]["duration"] == expected_ticks



@pytest.mark.parametrize("genre", [
    "pop", "rock", "hip-hop", "rap", "edm", "cinematic", "lofi",
    "ambient", "indian-fusion", "classical", "folk", "r-and-b",
])
def test_genre_grooves_are_meter_safe_and_reported(genre):
    brief = SongBrief(title=f"{genre} groove", genre=genre, duration_seconds=60, time_signature="6/8")
    arrangement = make_arrangement(brief)
    assert arrangement["groove_profile"] == genre
    bar_beats = arrangement["quarter_beats_per_bar"]
    for track_name in ("lead", "bass", "pad"):
        for event in arrangement["tracks"][track_name]:
            assert 0 <= event["beat"] < arrangement["bars"] * bar_beats
            assert event["duration_beats"] > 0
    for event in arrangement["tracks"]["drums"]:
        assert 0 <= event["beat"] < arrangement["bars"] * bar_beats
        assert event["kind"] in {"kick", "snare", "hat"}


def test_genre_profiles_produce_distinct_rhythmic_signatures():
    pop = make_arrangement(SongBrief(title="Pop", genre="pop", duration_seconds=60))
    edm = make_arrangement(SongBrief(title="EDM", genre="edm", duration_seconds=60))
    ambient = make_arrangement(SongBrief(title="Ambient", genre="ambient", duration_seconds=60))
    pop_kicks = [event["beat"] for event in pop["tracks"]["drums"] if event["kind"] == "kick"]
    edm_kicks = [event["beat"] for event in edm["tracks"]["drums"] if event["kind"] == "kick"]
    ambient_drums = ambient["tracks"]["drums"]
    assert pop_kicks != edm_kicks
    assert ambient_drums == []


def test_chorus_has_stronger_groove_than_intro():
    arrangement = make_arrangement(SongBrief(title="Dynamic arc", duration_seconds=360, genre="pop"))
    intro_kicks = [event["velocity"] for event in arrangement["tracks"]["drums"]
                   if event["kind"] == "kick" and arrangement["sections"][int(event["beat"] // 4)]["name"] == "intro"]
    chorus_kicks = [event["velocity"] for event in arrangement["tracks"]["drums"]
                    if event["kind"] == "kick" and arrangement["sections"][int(event["beat"] // 4)]["name"] in {"chorus", "final_chorus"}]
    assert intro_kicks and chorus_kicks
    assert max(chorus_kicks) > max(intro_kicks)


def test_instrumental_build_reports_mastering_stage(tmp_path):
    output = tmp_path / "instrumental"
    build_song(SongBrief(title="Mastered instrumental", duration_seconds=60), output)
    metadata = json.loads((output / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["mastering"]["status"] in {"mastered", "bypassed_ffmpeg_unavailable"}
    assert metadata["vocal_mix"] is None
    assert (output / "master.wav").is_file()


def test_mastering_fallback_copies_premaster_and_reports_bypass(tmp_path, monkeypatch):
    import shutil

    from song_builder.mastering import master_wav

    source = tmp_path / "premaster.wav"
    destination = tmp_path / "master.wav"
    source.write_bytes(b"premaster-data")
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    report = master_wav(source, destination)
    assert destination.read_bytes() == source.read_bytes()
    assert report["status"] == "bypassed_ffmpeg_unavailable"
    assert "no loudness or true-peak compliance" in report["note"]


def test_two_pass_mastering_uses_measured_loudnorm_values(tmp_path, monkeypatch):
    import json
    import shutil
    from types import SimpleNamespace

    from song_builder.mastering import master_wav

    source = tmp_path / "premaster.wav"
    destination = tmp_path / "master.wav"
    source.write_bytes(b"premaster")
    measurement = {
        "input_i": "-20.0", "input_tp": "-2.0", "input_lra": "4.0",
        "input_thresh": "-30.0", "target_offset": "0.5",
        "output_i": "-14.0", "output_tp": "-1.0", "output_lra": "4.0",
    }
    calls = []

    def fake_run(command, **_kwargs):
        calls.append(command)
        if len(calls) == 2:
            destination.write_bytes(b"mastered")
        return SimpleNamespace(stderr=json.dumps(measurement))

    monkeypatch.setattr(shutil, "which", lambda _name: "ffmpeg")
    monkeypatch.setattr("song_builder.mastering.subprocess.run", fake_run)
    report = master_wav(source, destination)
    assert len(calls) == 2
    filter_args = calls[1][calls[1].index("-af") + 1]
    assert "measured_I=-20.0" in filter_args
    assert "measured_TP=-2.0" in filter_args
    assert report["status"] == "mastered"
    assert report["measured_output"]["integrated_lufs"] == "-14.0"
    assert destination.read_bytes() == b"mastered"

def _write_fluidsynth_wav(path, sample_rate=44100, seconds=1.0, amplitude=0.2):
    import numpy as np

    count = int(sample_rate * seconds)
    t = np.arange(count) / sample_rate
    mono = (amplitude * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2")
    stereo = np.column_stack([mono, mono])
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(stereo.tobytes())


def _configure_fake_fluidsynth(monkeypatch, tmp_path, writer):
    from song_builder import audio

    soundfont = tmp_path / "bank.sf2"
    midi = tmp_path / "arrangement.mid"
    soundfont.write_bytes(b"test bank")
    midi.write_bytes(b"MThd test")
    monkeypatch.setenv("SONG_BUILDER_SOUNDFONT", str(soundfont))
    monkeypatch.setattr(audio.shutil, "which", lambda _name: "/usr/bin/fluidsynth")

    def fake_run(command, **kwargs):
        assert command[0] == "/usr/bin/fluidsynth"
        assert kwargs["timeout"] == 600
        generated = tmp_path / "generated.wav"
        writer(generated)
        target_index = command.index("-F") + 1
        generated.replace(command[target_index])
        return type("Result", (), {"stderr": "FluidSynth test", "stdout": ""})()

    monkeypatch.setattr(audio.subprocess, "run", fake_run)
    return midi, tmp_path / "fluidsynth-output.wav"


def test_fluidsynth_render_is_accepted_only_after_wav_validation(monkeypatch, tmp_path):
    from song_builder.audio import _render_with_soundfont

    midi, target = _configure_fake_fluidsynth(
        monkeypatch, tmp_path, lambda path: _write_fluidsynth_wav(path),
    )
    report = _render_with_soundfont(midi, target, 44100)
    assert report["renderer"] == "fluidsynth_soundfont"
    assert report["render_validation"] == {
        "wav_readable": True, "stereo_pcm16": True,
        "requested_sample_rate_matched": True,
        "non_silent": True, "content_quality_audited": False,
    }
    assert report["duration_seconds"] == pytest.approx(1.0)


def test_fluidsynth_silent_render_is_rejected_and_removed(monkeypatch, tmp_path):
    from song_builder.audio import _render_with_soundfont

    midi, target = _configure_fake_fluidsynth(
        monkeypatch, tmp_path, lambda path: _write_fluidsynth_wav(path, amplitude=0.0),
    )
    with pytest.raises(RuntimeError, match="silent audio"):
        _render_with_soundfont(midi, target, 44100)
    assert not target.exists()


def test_fluidsynth_sample_rate_mismatch_is_rejected(monkeypatch, tmp_path):
    from song_builder.audio import _render_with_soundfont

    midi, target = _configure_fake_fluidsynth(
        monkeypatch, tmp_path,
        lambda path: _write_fluidsynth_wav(path, sample_rate=48000),
    )
    with pytest.raises(RuntimeError, match="sample-rate mismatch"):
        _render_with_soundfont(midi, target, 44100)
    assert not target.exists()


@pytest.mark.parametrize("mood", [
    "uplifting", "emotional", "romantic", "dark", "energetic",
    "calm", "epic", "hopeful", "nostalgic", "aggressive",
])
def test_melody_is_chord_targeted_and_reports_mood_contour(mood):
    brief = SongBrief(title=f"Melody {mood}", mood=mood, duration_seconds=180)
    arrangement = make_arrangement(brief)
    assert arrangement["melody_design"]["engine"] == "phrase_aware_chord_targeted_v1"
    assert arrangement["melody_design"]["four_bar_motif_contour"]
    beats_per_bar = arrangement["quarter_beats_per_bar"]
    for bar_index, chord in enumerate(arrangement["chords"]):
        downbeat = next(
            event for event in arrangement["melody"]
            if event["beat"] == pytest.approx(bar_index * beats_per_bar)
        )
        chord_pitch_classes = {note % 12 for note in chord["notes"]}
        assert downbeat["note"] % 12 in chord_pitch_classes
        assert downbeat["harmonic_role"] == "chord_tone"


def test_melody_reuses_four_bar_phrase_positions_and_marks_passing_tones():
    arrangement = make_arrangement(SongBrief(title="Motif", duration_seconds=240))
    melody = arrangement["melody"]
    phrase_positions = [
        event["motif_position"] for event in melody
        if event["phrase_bar"] == 0
    ]
    assert phrase_positions
    assert set(event["harmonic_role"] for event in melody) == {
        "chord_tone", "passing_tone",
    }
    assert all(event["duration_beats"] > 0 for event in melody)


def test_chorus_melody_lifts_above_verse():
    arrangement = make_arrangement(SongBrief(title="Chorus lift", duration_seconds=360))
    beats_per_bar = arrangement["quarter_beats_per_bar"]
    section_by_bar = {item["bar"]: item["name"] for item in arrangement["sections"]}
    verse_notes = []
    chorus_notes = []
    for event in arrangement["melody"]:
        section = section_by_bar[int(event["beat"] // beats_per_bar)]
        if section == "verse":
            verse_notes.append(event["note"])
        elif section in {"chorus", "final_chorus"}:
            chorus_notes.append(event["note"])
    assert verse_notes and chorus_notes
    assert sum(chorus_notes) / len(chorus_notes) > sum(verse_notes) / len(verse_notes)


def test_melody_generation_is_deterministic():
    brief = SongBrief(title="Repeatable", mood="hopeful", duration_seconds=180)
    assert make_arrangement(brief)["melody"] == make_arrangement(brief)["melody"]
