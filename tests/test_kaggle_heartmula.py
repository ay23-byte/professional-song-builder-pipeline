from __future__ import annotations

import ast
import base64
import importlib.util
from pathlib import Path

_MODULE_PATH = Path(__file__).parents[1] / "scripts" / "run_kaggle_heartmula.py"
_SPEC = importlib.util.spec_from_file_location("run_kaggle_heartmula", _MODULE_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
clean_lyrics_for_heartmula = _MODULE.clean_lyrics_for_heartmula
make_remote_script = _MODULE.make_remote_script
make_tags = _MODULE.make_tags


def test_clean_lyrics_strips_inline_language_markers() -> None:
    raw = "[Verse 1]\n{hi}नई सुबह {en}new light\n[Chorus]\n{hi-Latn}ab udaan hai"
    cleaned = clean_lyrics_for_heartmula(raw)
    assert "{hi}" not in cleaned
    assert "{en}" not in cleaned
    assert "{hi-Latn}" not in cleaned
    assert "[Verse 1]\nनई सुबह new light\n[Chorus]\nab udaan hai" == cleaned


def test_make_tags_uses_directed_style_and_singing_tags() -> None:
    tags = make_tags({
        "genre": "indian-fusion",
        "mood": "hopeful",
        "vocal_style": "natural",
        "instruments": ["sitar", "tabla"],
    })
    assert "indian-fusion" in tags
    assert "hopeful" in tags
    assert "clear lead singing" in tags
    assert "sitar" in tags
    assert "tabla" in tags


def test_remote_kernel_is_valid_python_and_uses_fp16_gpu_path() -> None:
    lyrics = "[Verse]\nनयी सुबह, a new beginning"
    source = make_remote_script(lyrics, "indian-fusion,hopeful", 180_000)
    ast.parse(source)
    encoded = base64.b64encode(lyrics.encode("utf-8")).decode("ascii")
    assert encoded in source
    assert "--mula_dtype=fp16" in source
    assert "--lazy_load=true" in source
    assert "torch.cuda.is_available()" in source
    assert "refusing CPU fallback" in source
    assert "/kaggle/temp/ckpt" in source
    assert "/kaggle/working/heartmula_song.mp3" in source


def test_remote_report_does_not_claim_pronunciation_verified() -> None:
    source = make_remote_script("A sufficiently long lyric line for testing.", "pop", 120_000)
    assert '"singing_content_verified": False' in source
    assert '"language_pronunciation_verified": False' in source



def test_kaggle_api_token_is_accepted_and_authentication_is_preflighted(monkeypatch) -> None:
    calls = []
    monkeypatch.setenv("KAGGLE_API_TOKEN", "test-token")
    monkeypatch.delenv("KAGGLE_KEY", raising=False)
    monkeypatch.setattr(_MODULE, "run", lambda command, **kwargs: calls.append(command) or "ok")

    _MODULE.validate_kaggle_credentials("test-user")

    assert calls == [["kaggle", "kernels", "list", "--mine", "--page-size", "1"]]


def test_legacy_kaggle_key_is_still_supported(monkeypatch) -> None:
    calls = []
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    monkeypatch.setenv("KAGGLE_KEY", "legacy-key")
    monkeypatch.setattr(_MODULE, "run", lambda command, **kwargs: calls.append(command) or "ok")

    _MODULE.validate_kaggle_credentials("test-user")

    assert len(calls) == 1


def test_kaggle_auth_preflight_fails_with_actionable_message(monkeypatch) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "invalid-token")
    monkeypatch.delenv("KAGGLE_KEY", raising=False)
    monkeypatch.setattr(
        _MODULE,
        "run",
        lambda command, **kwargs: (_ for _ in ()).throw(RuntimeError("401 unauthorized")),
    )

    try:
        _MODULE.validate_kaggle_credentials("test-user")
    except RuntimeError as exc:
        assert "KAGGLE_API_TOKEN" in str(exc)
        assert "token value is never printed" in str(exc)
    else:
        raise AssertionError("Invalid Kaggle credentials must fail the preflight")


def test_kaggle_username_is_required_even_with_api_token(monkeypatch) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "test-token")
    try:
        _MODULE.validate_kaggle_credentials("")
    except RuntimeError as exc:
        assert "KAGGLE_USERNAME is required" in str(exc)
    else:
        raise AssertionError("Kernel owner username must be required")



def test_extract_kernel_id_uses_canonical_notebook_url_slug() -> None:
    output = (
        "Kernel version 1 successfully pushed. "
        "Please check progress at "
        "https://www.kaggle.com/code/test-user/song-builder-heartmula-12345"
    )
    assert _MODULE.extract_kernel_id(
        output, "test-user/song-builder-12345"
    ) == "test-user/song-builder-heartmula-12345"


def test_extract_kernel_id_falls_back_when_push_has_no_notebook_url() -> None:
    fallback = "test-user/song-builder-heartmula-12345"
    assert _MODULE.extract_kernel_id("Kernel pushed.", fallback) == fallback


def test_extract_kernel_id_rejects_unexpected_owner() -> None:
    try:
        _MODULE.extract_kernel_id(
            "https://www.kaggle.com/code/other-user/kernel-slug",
            "test-user/song-builder-heartmula-12345",
        )
    except RuntimeError as exc:
        assert "unexpected owner" in str(exc)
    else:
        raise AssertionError("Unexpected Kaggle owner must be rejected")
