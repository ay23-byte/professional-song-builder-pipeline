from song_builder.soundfont_preflight import inspect_soundfont


def write_sf2(path):
    path.write_bytes(b"RIFF" + (4).to_bytes(4, "little") + b"sfbk")


def test_missing_soundfont_is_not_ready(monkeypatch, tmp_path):
    monkeypatch.setattr("song_builder.soundfont_preflight.shutil.which", lambda _: None)
    report = inspect_soundfont(str(tmp_path / "missing.sf2"))
    assert report["soundfont"]["found"] is False
    assert report["summary"]["basic_prerequisites_present"] is False
    assert report["summary"]["render_test_performed"] is False
    assert report["summary"]["render_ready"] is False


def test_valid_sf2_and_fluidsynth_are_only_basic_prerequisites(monkeypatch, tmp_path):
    soundfont = tmp_path / "test.sf2"
    write_sf2(soundfont)
    monkeypatch.setattr("song_builder.soundfont_preflight.shutil.which", lambda _: "/usr/bin/fluidsynth")
    monkeypatch.setattr(
        "song_builder.soundfont_preflight.subprocess.run",
        lambda *args, **kwargs: type("Result", (), {"stdout": "FluidSynth 2", "stderr": "", "returncode": 0})(),
    )
    report = inspect_soundfont(str(soundfont))
    assert report["soundfont"]["format"] == "SF2"
    assert report["soundfont"]["valid_container"] is True
    assert report["fluidsynth"]["found"] is True
    assert report["summary"]["basic_prerequisites_present"] is True
    assert report["summary"]["render_test_performed"] is False
    assert report["summary"]["render_ready"] is False


def test_rejects_unrecognized_container(monkeypatch, tmp_path):
    soundfont = tmp_path / "bad.sf2"
    soundfont.write_bytes(b"not a soundfont")
    monkeypatch.setattr("song_builder.soundfont_preflight.shutil.which", lambda _: "/usr/bin/fluidsynth")
    report = inspect_soundfont(str(soundfont))
    assert report["soundfont"]["valid_container"] is False
    assert report["summary"]["basic_prerequisites_present"] is False


def test_reads_soundfont_from_environment(monkeypatch, tmp_path):
    soundfont = tmp_path / "env.sf2"
    write_sf2(soundfont)
    monkeypatch.setenv("SONG_BUILDER_SOUNDFONT", str(soundfont))
    monkeypatch.setattr("song_builder.soundfont_preflight.shutil.which", lambda _: None)
    report = inspect_soundfont()
    assert report["soundfont"]["found"] is True
    assert report["soundfont"]["format"] == "SF2"


def test_reports_sf3_as_not_yet_supported(monkeypatch, tmp_path):
    soundfont = tmp_path / "sample.sf3"
    soundfont.write_bytes(b"OggS" + b"\x00" * 20)
    monkeypatch.setattr("song_builder.soundfont_preflight.shutil.which", lambda _: "/usr/bin/fluidsynth")
    report = inspect_soundfont(str(soundfont))
    assert report["soundfont"]["format"] == "SF3"
    assert report["soundfont"]["valid_container"] is False
