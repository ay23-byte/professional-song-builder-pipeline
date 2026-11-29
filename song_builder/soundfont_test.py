"""Run a real short FluidSynth/SoundFont compatibility render."""
import pathlib
import tempfile

from .audio import _render_with_soundfont
from .composition import write_midi


def run_soundfont_test(soundfont=None, output="soundfont-test.wav", sample_rate=22050, timeout=120):
    """Render a tiny known MIDI phrase and validate the resulting WAV."""
    if not 8000 <= sample_rate <= 192000:
        raise ValueError("sample_rate must be between 8000 and 192000 Hz")
    if timeout < 1:
        raise ValueError("timeout must be a positive number of seconds")

    target = pathlib.Path(output).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    arrangement = {
        "bpm": 100,
        "time_signature": "4/4",
        "tracks": {
            "lead": [
                {"beat": 0, "duration_beats": 1.5, "note": 72, "velocity": 100},
                {"beat": 2, "duration_beats": 1.5, "note": 76, "velocity": 92},
            ],
            "bass": [
                {"beat": 0, "duration_beats": 2, "note": 48, "velocity": 88},
                {"beat": 2, "duration_beats": 2, "note": 43, "velocity": 84},
            ],
            "pad": [
                {"beat": 0, "duration_beats": 3.8, "note": 60, "velocity": 58},
                {"beat": 0, "duration_beats": 3.8, "note": 64, "velocity": 58},
                {"beat": 0, "duration_beats": 3.8, "note": 67, "velocity": 58},
            ],
            "drums": [
                {"beat": 0, "kind": "kick", "velocity": 90},
                {"beat": 2, "kind": "snare", "velocity": 80},
            ],
        },
    }
    with tempfile.TemporaryDirectory(prefix="song-builder-sf-test-") as temporary:
        midi = pathlib.Path(temporary) / "soundfont-test.mid"
        write_midi(arrangement, midi)
        report = _render_with_soundfont(
            midi, target, sample_rate, soundfont=soundfont, timeout=timeout,
        )

    if report is None:
        raise ValueError(
            "No SoundFont configured. Pass --soundfont or set SONG_BUILDER_SOUNDFONT."
        )

    return {
        "status": "soundfont_render_test_passed",
        "render_test_performed": True,
        "output_wav": str(target.resolve()),
        "midi_test_phrase_seconds_approx": 2.4,
        "musical_content_quality_audited": False,
        "note": (
            "A real MIDI-to-WAV render completed and passed technical audio checks. "
            "Listen to the WAV to judge instrument patches, balance, and musical quality."
        ),
        **report,
    }
