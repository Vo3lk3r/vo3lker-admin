from __future__ import annotations

import re
from pathlib import Path


def _fmt_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_caption_phrases(script: str, max_words: int = 9, max_chars: int = 48) -> list[str]:
    text = " ".join(line.strip() for line in script.splitlines() if line.strip())
    if not text:
        return ["Kein Inhalt."]
    text = re.sub(r"\s+", " ", text).strip()
    sentence_parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    chunks: list[str] = []
    for sentence in sentence_parts:
        words = sentence.split()
        current: list[str] = []
        for word in words:
            trial = " ".join(current + [word])
            if (len(current) + 1) <= max_words and len(trial) <= max_chars:
                current.append(word)
                continue
            if current:
                chunks.append(" ".join(current))
            current = [word]
        if current:
            chunks.append(" ".join(current))
    return chunks or ["Kein Inhalt."]


def build_caption_segments(
    script: str, total_duration_sec: float, min_segment_sec: float = 0.8, target_max_cps: float = 24.0
) -> list[dict[str, float | str]]:
    lines = split_caption_phrases(script)
    char_weights = [max(1, len(line)) for line in lines]
    total_weight = sum(char_weights)
    n = len(lines)
    if n == 0:
        return [{"start": 0.0, "end": max(0.0, total_duration_sec), "text": "Kein Inhalt."}]
    if (n * min_segment_sec) > total_duration_sec:
        effective_min = max(0.05, total_duration_sec / n)
    else:
        effective_min = min_segment_sec

    cps_bounds = [max(effective_min, (len(line) / max(1.0, target_max_cps))) for line in lines]
    total_bounds = sum(cps_bounds)
    durations: list[float]
    if total_bounds <= total_duration_sec:
        # Respect CPS bounds, then distribute remaining duration by character density.
        slack = total_duration_sec - total_bounds
        durations = [bound + (slack * (w / total_weight)) for bound, w in zip(cps_bounds, char_weights, strict=False)]
    else:
        # Not enough total duration to satisfy all CPS bounds -> best-effort char-based allocation.
        raw = [total_duration_sec * (w / total_weight) for w in char_weights]
        floored = [max(0.05, d) for d in raw]
        scale = total_duration_sec / sum(floored) if sum(floored) > 0 else 1.0
        durations = [d * scale for d in floored]

    cursor = 0.0
    out: list[dict[str, float | str]] = []
    for idx, line in enumerate(lines):
        dur = durations[idx]
        end = total_duration_sec if idx == len(lines) - 1 else cursor + dur
        out.append({"start": cursor, "end": end, "text": line})
        cursor = end
    if out and float(out[-1]["end"]) != total_duration_sec:
        out[-1]["end"] = total_duration_sec
    return out


def write_srt(path: Path, segments: list[dict[str, float | str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for i, seg in enumerate(segments, start=1):
        start = float(seg["start"])
        end = float(seg["end"])
        text = str(seg["text"])
        lines.append(str(i))
        lines.append(f"{_fmt_srt(start)} --> {_fmt_srt(end)}")
        lines.append(text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
