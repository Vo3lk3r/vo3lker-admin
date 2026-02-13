from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _extract_fail_checks(manifest: dict) -> list[str]:
    checks = manifest.get("checks", {}).get("qa_metrics", {}).get("checks", {})
    if not isinstance(checks, dict):
        return []
    failed = [k for k, v in checks.items() if not bool(v)]
    failed.sort()
    return failed


def _build(quarantine_root: Path, window: int) -> dict:
    entries: list[dict] = []
    runs = sorted([p for p in quarantine_root.glob("*") if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)
    for run_dir in runs[: max(1, window)]:
        manifest_path = run_dir / "run_manifest.json"
        if not manifest_path.exists():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        fail_checks = _extract_fail_checks(manifest)
        entries.append(
            {
                "run_id": str(manifest.get("run_id", run_dir.name)),
                "style": str(manifest.get("inputs", {}).get("style", "unknown")),
                "topic": str(manifest.get("inputs", {}).get("topic_text", "")),
                "quality_score": float(manifest.get("checks", {}).get("qa_metrics", {}).get("quality_score", 0.0)),
                "failed_checks": fail_checks,
                "retest_hint": "retry_offline_synth_no_music",
            }
        )
    top_failures: dict[str, int] = {}
    for row in entries:
        for chk in row.get("failed_checks", []):
            top_failures[chk] = top_failures.get(chk, 0) + 1
    top_failure_rows = [
        {"check": k, "count": v} for k, v in sorted(top_failures.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    return {
        "quarantine_runs": len(entries),
        "top_failure_checks": top_failure_rows,
        "runs": entries,
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Quarantine Triage",
        "",
        f"- quarantine_runs: {payload.get('quarantine_runs', 0)}",
        "",
        "## Top Failed Checks",
    ]
    for row in payload.get("top_failure_checks", []):
        lines.append(f"- {row['check']}: {row['count']}")
    lines.extend(["", "## Runs"])
    for row in payload.get("runs", []):
        lines.append(
            f"- {row['run_id']} | style={row['style']} | quality={row['quality_score']} | failed={','.join(row['failed_checks'])}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze quarantined runs and extract root causes.")
    parser.add_argument("--window", type=int, default=30)
    parser.add_argument("--json-out", default="output/autopilot/quarantine_triage.json")
    parser.add_argument("--md-out", default="output/autopilot/quarantine_triage.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(root / "dist" / "_quarantine", args.window)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
