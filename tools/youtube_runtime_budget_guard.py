from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _total_duration(summary: dict) -> float:
    total = 0.0
    for step in summary.get("steps", []):
        try:
            total += float(step.get("duration_s", 0.0))
        except Exception:
            continue
    return round(total, 3)


def main() -> int:
    parser = argparse.ArgumentParser(description="Guard autopilot runtime and failure budget.")
    parser.add_argument("--summary", default="output/autopilot/master/latest.json")
    parser.add_argument("--max-total-duration-sec", type=float, default=21000.0)
    parser.add_argument("--max-failed-steps", type=int, default=2)
    parser.add_argument("--json-out", default="output/autopilot/runtime_budget_guard.json")
    args = parser.parse_args()

    root = _repo_root()
    summary = _load(root / args.summary)
    total_duration = _total_duration(summary)
    failed_steps = int(summary.get("failed_steps", 0))
    status = "ok"
    violations: list[str] = []
    if total_duration > float(args.max_total_duration_sec):
        status = "fail"
        violations.append("total_duration_exceeded")
    if failed_steps > int(args.max_failed_steps):
        status = "fail"
        violations.append("failed_step_budget_exceeded")

    payload = {
        "status": status,
        "total_duration_sec": total_duration,
        "failed_steps": failed_steps,
        "max_total_duration_sec": float(args.max_total_duration_sec),
        "max_failed_steps": int(args.max_failed_steps),
        "violations": violations,
    }
    out_path = root / args.json_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
