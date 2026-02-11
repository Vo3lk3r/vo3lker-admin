from __future__ import annotations

import math
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class TTSResult:
    duration_sec: float
    sample_rate: int
    estimated_lufs: float
    true_peak_db: float
    preset: str
    provider: str


PRESET_RATE = {
    "neutral": 150,
    "storyteller": 135,
    "energetic": 165,
}


def _estimate_dbfs(samples: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(np.square(samples)))) + 1e-12
    return 20.0 * math.log10(rms)


def _db_to_gain(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _write_wav(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    pcm = np.clip(samples, -1.0, 1.0)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm16.tobytes())


def _synth_sentence(text: str, sample_rate: int, dur_sec: float) -> np.ndarray:
    n = max(1, int(sample_rate * dur_sec))
    t = np.linspace(0.0, dur_sec, n, endpoint=False)
    seed = sum(ord(c) for c in text) % 97
    base = 120.0 + seed
    tone = (
        0.55 * np.sin(2 * np.pi * base * t)
        + 0.30 * np.sin(2 * np.pi * base * 2.0 * t)
        + 0.15 * np.sin(2 * np.pi * base * 3.0 * t)
    )
    env = np.minimum(1.0, t * 12.0) * np.minimum(1.0, (dur_sec - t) * 10.0)
    return tone * env


def synthesize_voice(script: str, out_path: Path, preset: str = "storyteller") -> TTSResult:
    sample_rate = 24000
    wpm = PRESET_RATE.get(preset, PRESET_RATE["storyteller"])
    sentences = [line.strip() for line in script.splitlines() if line.strip()]
    chunks: list[np.ndarray] = []
    pause = np.zeros(int(sample_rate * 0.18), dtype=np.float32)

    for sentence in sentences:
        words = max(1, len(sentence.split()))
        dur = max(1.0, words / (wpm / 60.0))
        segment = _synth_sentence(sentence, sample_rate, dur).astype(np.float32)
        chunks.append(segment)
        chunks.append(pause)

    if not chunks:
        chunks = [np.zeros(sample_rate, dtype=np.float32)]

    samples = np.concatenate(chunks)

    # Post-process: normalize towards -14 LUFS proxy and apply true-peak limiter.
    current_dbfs = _estimate_dbfs(samples)
    target_dbfs = -14.0
    samples = samples * _db_to_gain(target_dbfs - current_dbfs)
    peak_limit = _db_to_gain(-1.0)
    peak = float(np.max(np.abs(samples)) + 1e-12)
    if peak > peak_limit:
        samples = samples * (peak_limit / peak)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    _write_wav(out_path, samples, sample_rate)

    estimated_lufs = _estimate_dbfs(samples)
    true_peak = 20.0 * math.log10(float(np.max(np.abs(samples)) + 1e-12))
    duration_sec = len(samples) / float(sample_rate)
    return TTSResult(
        duration_sec=duration_sec,
        sample_rate=sample_rate,
        estimated_lufs=estimated_lufs,
        true_peak_db=true_peak,
        preset=preset,
        provider="offline_synth_fallback",
    )
