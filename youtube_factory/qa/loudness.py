from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np


def _analyze_wav_proxy(path: Path) -> dict[str, float | str]:
    with wave.open(str(path), "rb") as handle:
        frames = handle.readframes(handle.getnframes())
        sample_rate = handle.getframerate()
    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(np.square(samples)) + 1e-12))
    loudness = 20.0 * math.log10(rms + 1e-12)
    peak = float(np.max(np.abs(samples)) + 1e-12)
    true_peak_db = 20.0 * math.log10(peak)
    silence_ratio = float(np.mean(np.abs(samples) < 0.01))
    clipping_samples = int(np.sum(np.abs(samples) >= 0.999))
    return {
        "estimated_lufs": loudness,
        "true_peak_db": true_peak_db,
        "duration_sec": len(samples) / float(sample_rate),
        "silence_ratio": silence_ratio,
        "clipping_samples": clipping_samples,
        "method": "rms_proxy",
    }


def _extract_loudnorm_json(stderr_text: str) -> dict[str, float] | None:
    start = stderr_text.rfind("{")
    end = stderr_text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        payload = json.loads(stderr_text[start : end + 1])
    except json.JSONDecodeError:
        return None
    try:
        input_i = float(payload["input_i"])
        input_tp = float(payload["input_tp"])
    except (KeyError, TypeError, ValueError):
        return None
    return {"estimated_lufs": input_i, "true_peak_db": input_tp}


def _find_ffmpeg() -> str | None:
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        exe = get_ffmpeg_exe()
        return exe if exe else None
    except Exception:
        return None


def _duration_from_wav(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def _analyze_ebur128(path: Path) -> dict[str, float | str] | None:
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        return None
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-nostats",
        "-i",
        str(path),
        "-af",
        "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except Exception:
        return None
    parsed = _extract_loudnorm_json(proc.stderr or "")
    if not parsed:
        return None
    proxy = _analyze_wav_proxy(path)
    parsed["duration_sec"] = _duration_from_wav(path)
    parsed["silence_ratio"] = proxy["silence_ratio"]
    parsed["clipping_samples"] = proxy["clipping_samples"]
    parsed["method"] = "ffmpeg_loudnorm"
    return parsed


def analyze_wav(path: Path) -> dict[str, float | str]:
    measured = _analyze_ebur128(path)
    if measured is not None:
        return measured
    return _analyze_wav_proxy(path)
