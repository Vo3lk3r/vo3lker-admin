from __future__ import annotations

import re
from pathlib import Path

from moviepy.editor import VideoFileClip

from youtube_factory.qa.loudness import analyze_wav


def _to_seconds(ts: str) -> float:
    hms, ms = ts.split(",")
    h, m, s = [int(x) for x in hms.split(":")]
    return (h * 3600) + (m * 60) + s + (int(ms) / 1000.0)


def analyze_caption_pacing(srt_path: Path) -> dict[str, float | bool]:
    if not srt_path.exists():
        return {"segments": 0, "avg_cps": 0.0, "max_cps": 0.0, "pacing_ok": False}
    raw = srt_path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    cps_values: list[float] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3:
            continue
        if "-->" not in lines[1]:
            continue
        t1, t2 = [x.strip() for x in lines[1].split("-->")]
        start = _to_seconds(t1)
        end = _to_seconds(t2)
        duration = max(0.05, end - start)
        text = " ".join(lines[2:])
        cps_values.append(len(text) / duration)
    if not cps_values:
        return {"segments": 0, "avg_cps": 0.0, "max_cps": 0.0, "pacing_ok": False}
    avg_cps = sum(cps_values) / len(cps_values)
    max_cps = max(cps_values)
    pacing_ok = avg_cps <= 17.0 and max_cps <= 24.0
    return {"segments": len(cps_values), "avg_cps": avg_cps, "max_cps": max_cps, "pacing_ok": pacing_ok}


def run_qa(dist_dir: Path, expected_files: list[str]) -> tuple[bool, dict[str, object]]:
    missing = [name for name in expected_files if not (dist_dir / name).exists()]
    audio_stats = analyze_wav(dist_dir / "voice.wav")
    lufs_ok = -15.0 <= float(audio_stats["estimated_lufs"]) <= -13.0
    peak_ok = float(audio_stats["true_peak_db"]) <= -1.0
    captions_ok = (dist_dir / "captions.srt").exists() and (dist_dir / "captions.srt").stat().st_size > 20
    pacing = analyze_caption_pacing(dist_dir / "captions.srt")
    caption_pacing_ok = bool(pacing["pacing_ok"])
    video16 = VideoFileClip(str(dist_dir / "video_16x9.mp4"))
    video9 = VideoFileClip(str(dist_dir / "video_9x16.mp4"))
    duration_delta = abs(float(video16.duration) - float(audio_stats["duration_sec"]))
    duration_ok = duration_delta < 1.2 and abs(float(video9.duration) - float(video16.duration)) < 1.2
    video16.close()
    video9.close()
    passed = not missing and lufs_ok and peak_ok and captions_ok and caption_pacing_ok and duration_ok
    metrics = {
        "missing_files": missing,
        "audio": audio_stats,
        "captions": pacing,
        "checks": {
            "lufs_ok": lufs_ok,
            "peak_ok": peak_ok,
            "captions_ok": captions_ok,
            "caption_pacing_ok": caption_pacing_ok,
            "duration_ok": duration_ok,
        },
        "duration_delta_sec": duration_delta,
    }
    return passed, metrics


def write_qa_report(path: Path, passed: bool, metrics: dict[str, object]) -> None:
    status = "PASS" if passed else "FAIL"
    lines = [
        "# QA Report",
        "",
        f"- Status: **{status}**",
        f"- Loudness Method: {metrics['audio'].get('method', 'unknown')}",
        f"- Estimated LUFS: {metrics['audio']['estimated_lufs']:.2f}",
        f"- True Peak dB: {metrics['audio']['true_peak_db']:.2f}",
        f"- Caption Avg CPS: {metrics['captions']['avg_cps']:.2f}",
        f"- Caption Max CPS: {metrics['captions']['max_cps']:.2f}",
        f"- Duration delta (audio vs 16:9): {metrics['duration_delta_sec']:.2f}s",
        f"- Checks: {metrics['checks']}",
        f"- Missing files: {metrics['missing_files']}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
