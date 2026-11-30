from __future__ import annotations

import ast
import importlib.util
import json
import sys
import types
from pathlib import Path

_MODULE_PATH = Path(__file__).parents[1] / "scripts" / "run_lightning_heartmula.py"
_SPEC = importlib.util.spec_from_file_location("run_lightning_heartmula", _MODULE_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MODULE
_SPEC.loader.exec_module(_MODULE)


def test_lightning_remote_script_is_valid_and_uses_studio_paths() -> None:
    source = _MODULE.make_lightning_remote_script(
        "[Verse]\nA sufficiently long lyric for the test.",
        "pop, hopeful, clear lead singing",
        120_000,
    )
    ast.parse(source)
    assert "/kaggle/" not in source
    assert "/teamspace/studios/this_studio/heartmula_output/heartmula_song.mp3" in source
    assert "/tmp/song-builder-heartmula/temp/ckpt" in source
    assert "torch.cuda.is_available()" in source
    assert "--mula_dtype=fp16" in source
    assert "--lazy_load=true" in source


def test_lightning_credentials_require_api_key_user_id_and_teamspace(monkeypatch) -> None:
    monkeypatch.setenv("LIGHTNING_API_KEY", "api-key")
    monkeypatch.setenv("LIGHTNING_USER_ID", "user-id")
    monkeypatch.setenv("LIGHTNING_TEAMSPACE", "owner/teamspace")
    assert _MODULE.validate_lightning_credentials() == ("owner/teamspace", "user-id")

    monkeypatch.delenv("LIGHTNING_API_KEY")
    try:
        _MODULE.validate_lightning_credentials()
    except RuntimeError as exc:
        assert "LIGHTNING_API_KEY" in str(exc)
    else:
        raise AssertionError("Missing Lightning credentials must be rejected")


def test_lightning_teamspace_must_be_owner_slug(monkeypatch) -> None:
    monkeypatch.setenv("LIGHTNING_API_KEY", "api-key")
    monkeypatch.setenv("LIGHTNING_USER_ID", "user-id")
    monkeypatch.setenv("LIGHTNING_TEAMSPACE", "not-a-slug")
    try:
        _MODULE.validate_lightning_credentials()
    except RuntimeError as exc:
        assert "owner/teamspace" in str(exc)
    else:
        raise AssertionError("A non-owner/teamspace value must be rejected")


def test_lightning_render_downloads_artifacts_and_stops_studio(tmp_path, monkeypatch) -> None:
    events: list[str] = []

    class FakeMachine:
        T4 = "T4"

    class FakeStudio:
        def __init__(self, *, name, teamspace):
            events.append(f"init:{name}:{teamspace}")

        def start(self, *, machine, max_runtime):
            assert machine == "T4"
            assert max_runtime == 5400
            events.append("start")

        def upload_file(self, local_path, *, remote_path):
            assert Path(local_path).is_file()
            assert remote_path == "lightning_heartmula_run.py"
            ast.parse(Path(local_path).read_text(encoding="utf-8"))
            events.append("upload")

        def run(self, command):
            assert command == "python lightning_heartmula_run.py"
            events.append("run")
            return "HeartMuLa render complete"

        def download_file(self, remote_path, *, file_path):
            destination = Path(file_path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if remote_path.endswith(".mp3"):
                destination.write_bytes(b"x" * 12_000)
            else:
                destination.write_text(
                    json.dumps({
                        "engine": "HeartMuLa-oss-3B-happy-new-year",
                        "singing_content_verified": False,
                        "language_pronunciation_verified": False,
                    }),
                    encoding="utf-8",
                )
            events.append("download:" + remote_path.rsplit("/", 1)[-1])

        def stop(self):
            events.append("stop")

    monkeypatch.setenv("LIGHTNING_API_KEY", "api-key")
    monkeypatch.setenv("LIGHTNING_USER_ID", "user-id")
    monkeypatch.setenv("LIGHTNING_TEAMSPACE", "owner/teamspace")
    monkeypatch.setitem(
        sys.modules,
        "lightning_sdk",
        types.SimpleNamespace(Machine=FakeMachine, Studio=FakeStudio),
    )

    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({"genre": "pop", "mood": "hopeful"}), encoding="utf-8")
    lyrics = tmp_path / "lyrics.txt"
    lyrics.write_text(
        "[Verse]\nThis is a sufficiently long lyric line for testing.",
        encoding="utf-8",
    )
    output = tmp_path / "output"

    result = _MODULE.render_with_lightning(
        brief_path=brief,
        lyrics_path=lyrics,
        output_dir=output,
        run_id="12345",
        duration_seconds=120,
    )

    assert result == output / "heartmula_song.mp3"
    assert result.stat().st_size == 12_000
    report = json.loads((output / "heartmula_render_report.json").read_text())
    assert report["provider"] == "Lightning AI free-credit T4 Studio"
    assert report["singing_content_verified"] is False
    assert events[-1] == "stop"
    assert "run" in events
