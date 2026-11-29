from song_builder.openutau_preflight import inspect_openutau_installation


def test_reports_missing_install_without_claiming_ready(tmp_path):
    report = inspect_openutau_installation(
        app_path=str(tmp_path / "missing.exe"),
        singers_dir=str(tmp_path / "missing-singers"),
    )
    assert report["openutau"]["found"] is False
    assert report["singer_directory"]["found"] is False
    assert report["summary"]["ready_to_render"] is False
    assert report["inspection"].startswith("read-only")


def test_inventories_voicebank_markers_without_claiming_language_support(tmp_path):
    app = tmp_path / "OpenUtau.exe"
    app.write_text("placeholder", encoding="utf-8")
    singers = tmp_path / "Singers"
    bank = singers / "ExampleDiffSinger"
    bank.mkdir(parents=True)
    (bank / "character.txt").write_text("Example", encoding="utf-8")
    (bank / "character.yaml").write_text("singer_type: diffsinger", encoding="utf-8")

    report = inspect_openutau_installation(str(app), str(singers))

    assert report["openutau"]["found"] is True
    assert report["summary"]["singer_count"] == 1
    assert report["summary"]["diffsinger_voicebank_marker_detected"] is True
    assert report["singers"][0]["language_support"].startswith("unknown")
    assert report["summary"]["ready_to_render"] is False


def test_ignores_non_singer_folders(tmp_path):
    singers = tmp_path / "Singers"
    (singers / "random-folder").mkdir(parents=True)
    report = inspect_openutau_installation(
        app_path=str(tmp_path / "missing.exe"), singers_dir=str(singers)
    )
    assert report["summary"]["singer_count"] == 0
