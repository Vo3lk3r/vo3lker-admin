from __future__ import annotations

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


def build_caption_segments(script: str, total_duration_sec: float) -> list[dict[str, float | str]]:
    lines = [line.strip() for line in script.splitlines() if line.strip()]
    if not lines:
        lines = ["Kein Inhalt."]
    total_words = sum(max(1, len(line.split())) for line in lines)
    cursor = 0.0
    out: list[dict[str, float | str]] = []
    for idx, line in enumerate(lines):
        words = max(1, len(line.split()))
        dur = total_duration_sec * (words / total_words)
        end = total_duration_sec if idx == len(lines) - 1 else cursor + dur
        out.append({"start": cursor, "end": end, "text": line})
        cursor = end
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
