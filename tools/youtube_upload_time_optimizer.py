from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_manifests(dist_root: Path, window: int) -> list[dict]:
    paths = list(dist_root.glob("*/run_manifest.json"))
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for path in paths[: max(1, window)]:
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def _build(manifests: list[dict]) -> dict:
    buckets: dict[int, dict[str, float]] = defaultdict(lambda: {"runs": 0.0, "qa": 0.0})
    for m in manifests:
        ts = str(m.get("timestamp_utc", ""))
        qa = bool(m.get("checks", {}).get("qa_passed", False))
        hour = 12
        try:
            hour = datetime.fromisoformat(ts.replace("Z", "+00:00")).hour
        except Exception:
            pass
        buckets[hour]["runs"] += 1
        buckets[hour]["qa"] += 1 if qa else 0
    rows = []
    for hour, v in buckets.items():
        runs = int(v["runs"])
        qa_rate = round(v["qa"] / max(1, runs), 3)
        rows.append({"hour_utc": hour, "runs": runs, "qa_rate": qa_rate, "score": round(qa_rate * runs, 3)})
    rows.sort(key=lambda r: r["score"], reverse=True)
    top = rows[:3]
    actions = [f"schedule_primary_publish_at_{r['hour_utc']:02d}:00_utc" for r in top] or [
        "collect_more_runs_for_timing_signal"
    ]
    return {"hours_analyzed": len(rows), "top_windows": top, "actions": actions}


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Upload Time Optimizer",
        "",
        f"- hours_analyzed: {payload.get('hours_analyzed', 0)}",
        "",
        "## Top Windows",
    ]
    for row in payload.get("top_windows", []):
        lines.append(f"- {row['hour_utc']:02d}:00 UTC | runs={row['runs']} qa_rate={row['qa_rate']}")
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Recommend upload windows by historical run quality.")
    parser.add_argument("--window", type=int, default=60)
    parser.add_argument("--json-out", default="output/autopilot/upload_time_optimizer.json")
    parser.add_argument("--md-out", default="output/autopilot/upload_time_optimizer.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_collect_manifests(root / "dist", args.window))
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
