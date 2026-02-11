from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from youtube_factory.qa.loudness import analyze_wav


def _write_tone(path: Path) -> None:
    sr = 24000
    t = np.linspace(0.0, 1.0, sr, endpoint=False)
    samples = (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    pcm = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sr)
        handle.writeframes(pcm.tobytes())


def test_loudness_analysis(tmp_path: Path) -> None:
    wav = tmp_path / "tone.wav"
    _write_tone(wav)
    stats = analyze_wav(wav)
    assert "estimated_lufs" in stats
    assert "true_peak_db" in stats
    assert stats["duration_sec"] > 0.9
