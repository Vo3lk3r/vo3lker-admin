from __future__ import annotations

import argparse
import json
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
    parser = argparse.ArgumentParser(description="Rollback recommendation guard.")
    parser.add_argument("--summary", default="output/autopilot/master/latest.json")
    parser.add_argument("--conversion-gate", default="output/autopilot/conversion_gate.json")
    parser.add_argument("--publish-readiness", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--live-signal", default="output/autopilot/live_signal_gate.json")
    parser.add_argument("--final-cut", default="output/autopilot/final_cut_gate.json")
    parser.add_argument("--json-out", default="output/autopilot/rollback_guard.json")
    parser.add_argument("--enforce", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    summary = _load(root / args.summary)
    conversion = _load(root / args.conversion_gate)
    publish = _load(root / args.publish_readiness)
    live = _load(root / args.live_signal)
    final_cut = _load(root / args.final_cut)

    reasons = []
    if str(summary.get("status", "unknown")) != "ok":
        reasons.append("latest_run_failed")
    if conversion and conversion.get("ok") is False:
        reasons.append("conversion_gate_fail")
    if publish and float(publish.get("publish_ready_rate", 0.0) or 0.0) < 0.6:
        reasons.append("publish_readiness_below_0_6")
    if live and live.get("ok") is False and str(live.get("decision", "")) != "skipped_block_scale":
        reasons.append("live_signal_blocked")
    if final_cut and str(final_cut.get("decision", "unknown")) == "block":
        reasons.append("final_cut_blocked")

    rollback_required = len(reasons) > 0
    action_plan = [
        "switch_mode_to:recovery",
        "set_batch_limit:1",
        "run_quarantine_recovery",
        "rerun_publish_readiness_and_final_cut_gate",
    ] if rollback_required else ["continue_with_current_mode"]

    payload = {
        "rollback_required": rollback_required,
        "reasons": reasons,
        "recommended_mode": "recovery" if rollback_required else "daily",
        "action_plan": action_plan,
    }

    out = root / args.json_out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    if args.enforce and rollback_required:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
