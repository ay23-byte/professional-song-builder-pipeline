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
make_remote_script = _MODULE.make_remote_script
make_tags = _MODULE.make_tags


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
