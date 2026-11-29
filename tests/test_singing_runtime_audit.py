import json

from song_builder.singing_runtime_audit import audit_singing_runtime


def test_runtime_audit_is_explicitly_not_a_singing_qualification(monkeypatch):
    monkeypatch.setenv("SONG_BUILDER_SINGING_RENDERER", "private-renderer-command")
    report = audit_singing_runtime()
    assert report["purpose"] == "runner_inventory_not_singing_qualification"
    assert report["assessment"]["automatic_singing_ready"] is False
    assert report["assessment"]["speech_tts_is_singing"] is False
    assert report["configured_assets"]["renderer_secret_configured"] is True
    assert "private-renderer-command" not in json.dumps(report)


def test_runtime_audit_reports_expected_inventory_sections():
    report = audit_singing_runtime()
    assert {"host", "accelerators", "commands", "python_modules"} <= report.keys()
    assert "cpu_count" in report["host"]
    assert "nvidia_smi_available" in report["accelerators"]
