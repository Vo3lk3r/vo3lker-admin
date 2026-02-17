from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Runtime/cost anomaly guard.")
    parser.add_argument("--summary", default="output/autopilot/master/latest.json")
    parser.add_argument("--history", default="output/autopilot/master_runs.jsonl")
    parser.add_argument("--json-out", default="output/autopilot/runtime_cost_guard.json")
    parser.add_argument("--hour-cost", type=float, default=2.0)
    parser.add_argument("--max-duration-sec", type=float, default=21000.0)
    parser.add_argument("--max-failed-steps", type=int, default=2)
    parser.add_argument("--telegram-on-fail", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    summary = _load(root / args.summary)

    total_duration = 0.0
    for s in summary.get("steps", []):
        try:
            total_duration += float(s.get("duration_s", 0.0) or 0.0)
        except Exception:
            continue
    failed_steps = int(summary.get("failed_steps", 0) or 0)
    est_cost = round((total_duration / 3600.0) * float(args.hour_cost), 3)

    violations = []
    if total_duration > float(args.max_duration_sec):
        violations.append("duration_exceeded")
    if failed_steps > int(args.max_failed_steps):
        violations.append("failed_steps_exceeded")

    status = "ok" if not violations else "fail"
    payload = {
        "status": status,
        "run_id": summary.get("run_id", "n/a"),
        "total_duration_sec": round(total_duration, 3),
        "failed_steps": failed_steps,
        "estimated_cost": est_cost,
        "hour_cost": float(args.hour_cost),
        "max_duration_sec": float(args.max_duration_sec),
        "max_failed_steps": int(args.max_failed_steps),
        "violations": violations,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    out = root / args.json_out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.telegram_on_fail and status != "ok":
        try:
            from tools.telegram_runtime import send_telegram_message

            send_telegram_message(
                f"[RuntimeCostGuard] FAIL run={payload['run_id']} violations={','.join(violations)} cost={est_cost}"
            )
        except Exception:
            pass

    print(json.dumps(payload, ensure_ascii=False))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
