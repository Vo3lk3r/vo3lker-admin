from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _ramp(cfg: dict, now: datetime) -> float:
    base = float(cfg.get("base", 0.0))
    max_value = float(cfg.get("max", base))
    step = float(cfg.get("step", 0.0))
    step_days = int(cfg.get("step_days", 7))
    start_date = str(cfg.get("start_date", "2026-02-12"))
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
    except Exception:
        return round(base, 3)
    days = max(0, (now - start).days)
    n_steps = int(days // step_days) if step_days > 0 else 0
    value = base + (n_steps * step)
    value = min(max_value, max(0.0, value))
    return round(value, 3)


def _next_week(cfg: dict, now: datetime) -> float:
    return _ramp(cfg, now=now + timedelta(days=7))


def _build(profile: dict, blindspot: dict, publish: dict, now: datetime) -> dict:
    gates = profile.get("gates", {}) if isinstance(profile, dict) else {}
    publish_cfg = gates.get("publish_ready", {}) if isinstance(gates, dict) else {}
    live_cfg = gates.get("live_ready", {}) if isinstance(gates, dict) else {}

    current_publish = _ramp(publish_cfg, now)
    current_live = _ramp(live_cfg, now)
    next_publish = _next_week(publish_cfg, now)
    next_live = _next_week(live_cfg, now)

    if str(blindspot.get("decision", "")).strip() == "block_scale":
        current_publish = float(publish_cfg.get("warmup_when_block_scale", current_publish))
        current_live = float(live_cfg.get("warmup_when_block_scale", current_live))
        next_publish = current_publish
        next_live = current_live

    publish_rate = float(publish.get("publish_ready_rate", 0.0))
    live_rate = float(publish.get("live_ready_rate", 0.0))
    can_escalate = (
        blindspot.get("decision") != "block_scale" and publish_rate >= current_publish and live_rate >= current_live
    )

    decision = "defer"
    reason = "blindspot_blocks_scale"
    if can_escalate:
        decision = "escalate_next_week"
        reason = "current_thresholds_met"
    elif blindspot.get("decision") != "block_scale":
        reason = "metrics_below_threshold"

    return {
        "decision": decision,
        "reason": reason,
        "current_thresholds": {
            "publish_ready_rate": round(current_publish, 3),
            "live_ready_rate": round(current_live, 3),
        },
        "next_week_thresholds": {
            "publish_ready_rate": round(next_publish, 3),
            "live_ready_rate": round(next_live, 3),
        },
        "current_metrics": {
            "publish_ready_rate": round(publish_rate, 3),
            "live_ready_rate": round(live_rate, 3),
        },
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Gate Escalation Report",
        "",
        f"- decision: {payload.get('decision')}",
        f"- reason: {payload.get('reason')}",
        f"- current.publish_ready_rate: {payload.get('current_thresholds', {}).get('publish_ready_rate')}",
        f"- current.live_ready_rate: {payload.get('current_thresholds', {}).get('live_ready_rate')}",
        f"- next_week.publish_ready_rate: {payload.get('next_week_thresholds', {}).get('publish_ready_rate')}",
        f"- next_week.live_ready_rate: {payload.get('next_week_thresholds', {}).get('live_ready_rate')}",
        f"- metrics.publish_ready_rate: {payload.get('current_metrics', {}).get('publish_ready_rate')}",
        f"- metrics.live_ready_rate: {payload.get('current_metrics', {}).get('live_ready_rate')}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create weekly gate escalation recommendation report.")
    parser.add_argument("--profile", default="daily", choices=["daily", "batch", "qa-only"])
    parser.add_argument("--profiles", default="tools/autopilot_profiles.json")
    parser.add_argument("--blindspot", default="output/autopilot/blindspot_audit.json")
    parser.add_argument("--publish-readiness", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--json-out", default="output/autopilot/gate_escalation_report.json")
    parser.add_argument("--md-out", default="output/autopilot/gate_escalation_report.md")
    args = parser.parse_args()

    root = _repo_root()
    profiles = _load_json(root / args.profiles)
    profile = profiles.get(args.profile, {}) if isinstance(profiles, dict) else {}
    blindspot = _load_json(root / args.blindspot)
    publish = _load_json(root / args.publish_readiness)
    payload = _build(profile=profile, blindspot=blindspot, publish=publish, now=datetime.now())

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
