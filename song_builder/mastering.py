"""Optional two-pass FFmpeg loudness mastering for final WAV files.

When FFmpeg is unavailable, the source is copied unchanged and the report says so.
The original vocal and instrumental stems are never modified.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path


def _loudnorm_measurement(stderr):
    """Extract FFmpeg's final loudnorm JSON object from stderr."""
    matches = re.findall(r"\{\s*\n?\s*\"input_i\".*?\}", stderr, flags=re.DOTALL)
    if not matches:
        raise RuntimeError("FFmpeg loudnorm did not return its measurement JSON.")
    try:
        return json.loads(matches[-1])
    except json.JSONDecodeError as exc:
        raise RuntimeError("Could not parse FFmpeg loudnorm measurement output.") from exc


def master_wav(source, destination, target_lufs=-14.0, true_peak_db=-1.0, target_lra=11.0):
    """Apply measured two-pass EBU R128 loudness normalization when FFmpeg exists."""
    source_path = Path(source)
    destination_path = Path(destination)
    if not source_path.is_file():
        raise FileNotFoundError(f"premaster WAV not found: {source_path}")
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        shutil.copy2(source_path, destination_path)
        return {
            "status": "bypassed_ffmpeg_unavailable",
            "engine": None,
            "target_integrated_lufs": target_lufs,
            "target_true_peak_dbtp": true_peak_db,
            "target_loudness_range_lu": target_lra,
            "note": "Copied premaster unchanged; no loudness or true-peak compliance is claimed.",
        }

    base_filter = f"loudnorm=I={target_lufs}:TP={true_peak_db}:LRA={target_lra}"
    measured = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostats", "-i", str(source_path),
         "-af", f"{base_filter}:print_format=json", "-f", "null", "-"],
        check=True, capture_output=True, text=True,
    )
    values = _loudnorm_measurement(measured.stderr)
    required = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    if any(key not in values or values[key] in {"-inf", "inf", "nan"} for key in required):
        raise RuntimeError("FFmpeg loudnorm measurement is incomplete; refusing to label output mastered.")

    second_filter = (
        f"{base_filter}:measured_I={values['input_i']}:"
        f"measured_TP={values['input_tp']}:measured_LRA={values['input_lra']}:"
        f"measured_thresh={values['input_thresh']}:offset={values['target_offset']}:"
        "linear=true:print_format=json"
    )
    rendered = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-nostats", "-i", str(source_path),
         "-af", second_filter, "-ar", "44100", "-c:a", "pcm_s16le",
         str(destination_path)],
        check=True, capture_output=True, text=True,
    )
    output_values = _loudnorm_measurement(rendered.stderr)
    return {
        "status": "mastered",
        "engine": "ffmpeg_loudnorm_two_pass",
        "target_integrated_lufs": target_lufs,
        "target_true_peak_dbtp": true_peak_db,
        "target_loudness_range_lu": target_lra,
        "measured_input": {
            "integrated_lufs": values.get("input_i"),
            "true_peak_dbtp": values.get("input_tp"),
            "loudness_range_lu": values.get("input_lra"),
        },
        "measured_output": {
            "integrated_lufs": output_values.get("output_i"),
            "true_peak_dbtp": output_values.get("output_tp"),
            "loudness_range_lu": output_values.get("output_lra"),
        },
        "note": "Two-pass EBU R128 loudnorm processing; verify by listening before release.",
    }
