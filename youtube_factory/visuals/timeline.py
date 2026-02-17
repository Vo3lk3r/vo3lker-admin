from __future__ import annotations


def build_timeline(lines: list[str], total_duration_sec: float) -> list[dict[str, float | str]]:
    cleaned = [line.strip() for line in lines if line.strip()]
    if not cleaned:
        cleaned = ["Fallback Segment"]
    slot = total_duration_sec / len(cleaned)
    out: list[dict[str, float | str]] = []
    for i, text in enumerate(cleaned):
        start = i * slot
        end = total_duration_sec if i == len(cleaned) - 1 else (i + 1) * slot
        out.append({"start": start, "end": end, "text": text})
    return out
