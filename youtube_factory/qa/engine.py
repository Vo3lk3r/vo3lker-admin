from __future__ import annotations

from pathlib import Path

from moviepy.editor import VideoFileClip

from youtube_factory.qa.loudness import analyze_wav


def run_qa(dist_dir: Path, expected_files: list[str]) -> tuple[bool, dict[str, object]]:
    missing = [name for name in expected_files if not (dist_dir / name).exists()]
    audio_stats = analyze_wav(dist_dir / "voice.wav")
    lufs_ok = -15.0 <= float(audio_stats["estimated_lufs"]) <= -13.0
    peak_ok = float(audio_stats["true_peak_db"]) <= -1.0
    captions_ok = (dist_dir / "captions.srt").exists() and (dist_dir / "captions.srt").stat().st_size > 20
    video16 = VideoFileClip(str(dist_dir / "video_16x9.mp4"))
    video9 = VideoFileClip(str(dist_dir / "video_9x16.mp4"))
    duration_delta = abs(float(video16.duration) - float(audio_stats["duration_sec"]))
    duration_ok = duration_delta < 1.2 and abs(float(video9.duration) - float(video16.duration)) < 1.2
    video16.close()
    video9.close()
    passed = not missing and lufs_ok and peak_ok and captions_ok and duration_ok
    metrics = {
        "missing_files": missing,
        "audio": audio_stats,
        "checks": {
            "lufs_ok": lufs_ok,
            "peak_ok": peak_ok,
            "captions_ok": captions_ok,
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
        f"- Duration delta (audio vs 16:9): {metrics['duration_delta_sec']:.2f}s",
        f"- Checks: {metrics['checks']}",
        f"- Missing files: {metrics['missing_files']}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
