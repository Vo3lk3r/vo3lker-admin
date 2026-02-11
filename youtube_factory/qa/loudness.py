from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np


def analyze_wav(path: Path) -> dict[str, float]:
    with wave.open(str(path), "rb") as handle:
        frames = handle.readframes(handle.getnframes())
        sample_rate = handle.getframerate()
    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(np.square(samples)) + 1e-12))
    loudness = 20.0 * math.log10(rms + 1e-12)
    peak = float(np.max(np.abs(samples)) + 1e-12)
    true_peak_db = 20.0 * math.log10(peak)
    return {
        "estimated_lufs": loudness,
        "true_peak_db": true_peak_db,
        "duration_sec": len(samples) / float(sample_rate),
    }
