from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _extract_failed_checks(manifest: dict) -> list[str]:
    checks = manifest.get("checks", {}).get("qa_metrics", {}).get("checks", {})
    if not isinstance(checks, dict):
        return []
    failed = [str(k) for k, v in checks.items() if not bool(v)]
    failed.sort()
    return failed


def _is_recoverable_failed_checks(failed_checks: list[str]) -> bool:
    if not failed_checks:
        return False
    allowed = {"lufs_ok", "caption_pacing_ok", "editing_ok"}
    return set(failed_checks).issubset(allowed)


def _find_candidates(quarantine_root: Path, window: int, limit: int) -> list[dict]:
    runs = sorted([p for p in quarantine_root.glob("*") if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[dict] = []
    for run_dir in runs[: max(1, window)]:
        manifest_path = run_dir / "run_manifest.json"
        if not manifest_path.exists():
            continue
        manifest = _load_json(manifest_path)
        if not manifest:
            continue
        failed_checks = _extract_failed_checks(manifest)
        if not _is_recoverable_failed_checks(failed_checks):
            continue
        topic = str(manifest.get("inputs", {}).get("topic_text", "")).strip()
        style = str(manifest.get("inputs", {}).get("style", "tech_authority")).strip() or "tech_authority"
        if not topic:
            continue
        out.append(
            {
                "old_run_id": str(manifest.get("run_id", run_dir.name)),
                "run_dir": run_dir,
                "topic": topic,
                "style": style,
                "failed_checks": failed_checks,
            }
        )
        if len(out) >= max(1, limit):
            break
    return out


def _write_topic_file(path: Path, topic: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(topic.strip() + "\n", encoding="utf-8")


def _parse_run_id(stdout: str) -> str:
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("run_id="):
            return line.split("=", 1)[1].strip()
    return ""


def _run_recovery(
    root: Path, topic: str, style: str, timeout_sec: int, transcript_provider: str
) -> tuple[bool, str, str]:
    py = root / ".venv" / "Scripts" / "python.exe"
    if not py.exists():
        return False, "", "missing_python"
    topic_path = root / "output" / "autopilot" / "recovery_topics" / f"{style}.md"
    _write_topic_file(topic_path, topic)
    cmd = [
        str(py),
        "-m",
        "youtube_factory.pipeline.run",
        "--topic",
        str(topic_path),
        "--style",
        style,
        "--tts-provider",
        "offline_synth",
        "--transcript-provider",
        transcript_provider,
        "--no-music",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            text=True,
            capture_output=True,
            timeout=max(60, timeout_sec),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "", "timeout"
    run_id = _parse_run_id(proc.stdout or "")
    if proc.returncode != 0 or not run_id:
        return False, run_id, "pipeline_fail"
    manifest_path = root / "dist" / run_id / "run_manifest.json"
    manifest = _load_json(manifest_path)
    qa_ok = bool(manifest.get("checks", {}).get("qa_passed", False))
    return qa_ok, run_id, ""


def _archive_recovered(quarantine_dir: Path, old_run_id: str, new_run_id: str) -> None:
    target_root = quarantine_dir.parent / "_quarantine_resolved"
    target_root.mkdir(parents=True, exist_ok=True)
    src = quarantine_dir / old_run_id
    if not src.exists():
        return
    dst = target_root / old_run_id
    if dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
    shutil.move(str(src), str(dst))
    marker = {
        "old_run_id": old_run_id,
        "recovered_run_id": new_run_id,
        "status": "recovered",
    }
    (dst / "RECOVERED.json").write_text(json.dumps(marker, indent=2, ensure_ascii=False), encoding="utf-8")


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Quarantine Recovery",
        "",
        f"- attempted: {payload.get('attempted', 0)}",
        f"- recovered: {payload.get('recovered', 0)}",
        f"- remaining_quarantine_runs: {payload.get('remaining_quarantine_runs', 0)}",
        f"- status: {payload.get('status', 'unknown')}",
        "",
        "## Attempts",
    ]
    for row in payload.get("attempts", []):
        lines.append(
            f"- old={row.get('old_run_id')} -> new={row.get('new_run_id', '')} | ok={row.get('recovered')} | reason={row.get('reason', '')}"
        )
    if not payload.get("attempts"):
        lines.append("- none")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Try to auto-recover quarantined runs with known QA-fix profile.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--timeout-sec", type=int, default=900)
    parser.add_argument(
        "--transcript-provider",
        type=str,
        default="auto",
        choices=["auto", "whisper", "vosk", "none"],
    )
    parser.add_argument("--json-out", default="output/autopilot/quarantine_recovery.json")
    parser.add_argument("--md-out", default="output/autopilot/quarantine_recovery.md")
    args = parser.parse_args()

    root = _repo_root()
    quarantine_root = root / "dist" / "_quarantine"
    candidates = _find_candidates(quarantine_root, args.window, args.limit)

    attempts: list[dict] = []
    recovered = 0
    for item in candidates:
        ok, new_run_id, reason = _run_recovery(
            root, item["topic"], item["style"], args.timeout_sec, args.transcript_provider
        )
        attempts.append(
            {
                "old_run_id": item["old_run_id"],
                "new_run_id": new_run_id,
                "style": item["style"],
                "failed_checks": item["failed_checks"],
                "recovered": ok,
                "reason": reason,
            }
        )
        if ok:
            recovered += 1
            _archive_recovered(quarantine_root, item["old_run_id"], new_run_id)

    remaining = len([p for p in quarantine_root.glob("*") if p.is_dir()]) if quarantine_root.exists() else 0
    payload = {
        "attempted": len(attempts),
        "recovered": recovered,
        "remaining_quarantine_runs": remaining,
        "status": "ok" if len(attempts) == 0 or recovered > 0 else "warn",
        "attempts": attempts,
    }
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
