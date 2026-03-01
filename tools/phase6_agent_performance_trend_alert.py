#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows


def _append_jsonl(path: Path, item: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(item, ensure_ascii=False) + "\n")


def _safe_ratio(a: Any, b: Any) -> float | None:
    try:
        num = float(a)
        den = float(b)
    except Exception:
        return None
    if den <= 0:
        return None
    return num / den


def _classify(value: float | None, warn: float, critical: float) -> str:
    if value is None:
        return "unknown"
    if value >= critical:
        return "critical"
    if value >= warn:
        return "warn"
    return "ok"


def _build_snapshot_entry(snapshot: dict[str, Any]) -> dict[str, Any]:
    checks = snapshot.get("checks", [])
    agents: list[dict[str, Any]] = []
    for c in checks:
        agent = str(c.get("agent", "")).strip()
        if not agent:
            continue
        agents.append(
            {
                "agent": agent,
                "duration_seconds": c.get("duration_seconds"),
                "duration_budget_seconds": c.get("duration_budget_seconds"),
                "retries_used": c.get("retries_used"),
                "retry_budget": c.get("retry_budget"),
            }
        )
    return {
        "timestamp_utc": _utc_now(),
        "source_status": snapshot.get("status"),
        "source_profile": snapshot.get("profile"),
        "agents": agents,
    }


def _evaluate_alerts(
    *,
    entry: dict[str, Any],
    history_len: int,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    thresholds = cfg.get("thresholds", {})
    dur_warn = float(thresholds.get("duration_utilization_warn", 0.9))
    dur_crit = float(thresholds.get("duration_utilization_critical", 1.0))
    ret_warn = float(thresholds.get("retry_utilization_warn", 0.8))
    ret_crit = float(thresholds.get("retry_utilization_critical", 1.0))
    min_points = int(cfg.get("min_history_points_for_alert", 1))

    alerts: list[dict[str, Any]] = []
    for agent in entry.get("agents", []):
        dur_ratio = _safe_ratio(agent.get("duration_seconds"), agent.get("duration_budget_seconds"))
        ret_ratio = _safe_ratio(agent.get("retries_used"), agent.get("retry_budget"))
        dur_level = _classify(dur_ratio, dur_warn, dur_crit)
        ret_level = _classify(ret_ratio, ret_warn, ret_crit)

        level = "ok"
        reasons: list[str] = []
        if dur_level == "critical" or ret_level == "critical":
            level = "critical"
        elif dur_level == "warn" or ret_level == "warn":
            level = "warn"

        if level != "ok" and history_len >= min_points:
            if dur_level in {"warn", "critical"}:
                reasons.append(f"duration_utilization={dur_ratio:.3f}")
            if ret_level in {"warn", "critical"}:
                reasons.append(f"retry_utilization={ret_ratio:.3f}")
            alerts.append(
                {
                    "agent": agent.get("agent"),
                    "level": level,
                    "reasons": reasons,
                    "duration_utilization": dur_ratio,
                    "retry_utilization": ret_ratio,
                }
            )

    critical_count = sum(1 for a in alerts if a["level"] == "critical")
    warn_count = sum(1 for a in alerts if a["level"] == "warn")
    status = "pass"
    if critical_count > 0:
        status = "fail"
    elif warn_count > 0:
        status = "warn"

    return {
        "status": status,
        "history_points": history_len,
        "alerts": alerts,
        "critical_count": critical_count,
        "warn_count": warn_count,
        "thresholds": thresholds,
    }


def _render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase6 Agent Performance Trend Alert Report",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Status: `{report['status']}`",
        f"- History Points: `{report['history_points']}`",
        f"- Critical Alerts: `{report['critical_count']}`",
        f"- Warning Alerts: `{report['warn_count']}`",
        "",
        "## Alerts",
        "",
    ]
    if not report["alerts"]:
        lines.append("- none")
    else:
        for a in report["alerts"]:
            lines.append(f"- `{a['agent']}` [{a['level']}]: {', '.join(a['reasons'])}")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Track agent performance budget trends and emit alert thresholds.")
    parser.add_argument("--snapshot-json", required=True)
    parser.add_argument("--thresholds", default="config/phase6_agent_performance_alert_thresholds.json")
    parser.add_argument("--history-jsonl", default="reports/phase6/agent_performance_budget_trend.jsonl")
    parser.add_argument("--out-json", default="reports/phase6/agent_performance_budget_alert_latest.json")
    parser.add_argument("--out-md", default="reports/phase6/agent_performance_budget_alert_latest.md")
    parser.add_argument("--strict", action="store_true", help="Exit 10 on critical alerts.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    snapshot = _read_json(Path(args.snapshot_json))
    cfg = _read_json(Path(args.thresholds))
    history_path = Path(args.history_jsonl)
    history = _read_jsonl(history_path)

    entry = _build_snapshot_entry(snapshot)
    _append_jsonl(history_path, entry)
    history_len = len(history) + 1

    eval_result = _evaluate_alerts(entry=entry, history_len=history_len, cfg=cfg)
    report = {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase6_agent_performance_trend_alert",
        **eval_result,
    }

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(report), encoding="utf-8")
    print(json.dumps({"status": report["status"], "critical_count": report["critical_count"], "warn_count": report["warn_count"]}))

    if args.strict and report["critical_count"] > 0:
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
