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


def _trend_to_proxy_burn_rate(level: str) -> float:
    l = level.lower().strip()
    if l == "critical":
        return 1.15
    if l == "warn":
        return 0.95
    return 0.0


def build_report(
    *,
    snapshot: dict[str, Any],
    trend_alert: dict[str, Any] | None,
    policy: dict[str, Any],
) -> dict[str, Any]:
    thresholds = policy.get("thresholds", {})
    dur_warn = float(thresholds.get("duration_utilization_warn", 0.85))
    dur_crit = float(thresholds.get("duration_utilization_critical", 1.0))
    ret_warn = float(thresholds.get("retry_utilization_warn", 0.75))
    ret_crit = float(thresholds.get("retry_utilization_critical", 1.0))
    burn_warn = float(thresholds.get("burn_rate_warn", 0.85))
    burn_crit = float(thresholds.get("burn_rate_critical", 1.0))

    trend_by_agent: dict[str, dict[str, Any]] = {}
    if trend_alert:
        for item in trend_alert.get("alerts", []):
            if isinstance(item, dict):
                trend_by_agent[str(item.get("agent", "")).strip()] = item

    owners = policy.get("owners", {})
    findings: list[dict[str, Any]] = []
    agent_rows: list[dict[str, Any]] = []
    escalations: list[dict[str, Any]] = []

    for check in snapshot.get("checks", []):
        agent = str(check.get("agent", "")).strip()
        if not agent:
            continue
        owner_cfg = owners.get(agent, {})
        owner_name = str(owner_cfg.get("owner", "")).strip()
        primary_channel = str(owner_cfg.get("primary_channel", "")).strip()
        escalation_channel = str(owner_cfg.get("escalation_channel", "")).strip()
        if not owner_name:
            findings.append(
                {
                    "code": "missing_owner_mapping",
                    "severity": "error",
                    "message": f"missing owner mapping for agent {agent}",
                }
            )

        dur_ratio = _safe_ratio(check.get("duration_seconds"), check.get("duration_budget_seconds"))
        ret_ratio = _safe_ratio(check.get("retries_used"), check.get("retry_budget"))
        dur_level = _classify(dur_ratio, dur_warn, dur_crit)
        ret_level = _classify(ret_ratio, ret_warn, ret_crit)

        trend = trend_by_agent.get(agent)
        trend_level = str((trend or {}).get("level", "")).lower()
        if trend_level not in {"warn", "critical"}:
            trend_level = "ok"

        util_proxy = (
            max(v for v in [dur_ratio, ret_ratio] if v is not None) if (dur_ratio is not None or ret_ratio is not None) else None
        )
        trend_proxy = _trend_to_proxy_burn_rate(trend_level)
        burn_rate = max(util_proxy or 0.0, trend_proxy)
        burn_level = _classify(burn_rate, burn_warn, burn_crit)

        overall = "ok"
        if "critical" in {dur_level, ret_level, trend_level, burn_level}:
            overall = "critical"
        elif "warn" in {dur_level, ret_level, trend_level, burn_level}:
            overall = "warn"
        elif "unknown" in {dur_level, ret_level}:
            overall = "warn"

        agent_row = {
            "agent": agent,
            "owner": owner_name,
            "duration_utilization": dur_ratio,
            "retry_utilization": ret_ratio,
            "duration_level": dur_level,
            "retry_level": ret_level,
            "trend_level": trend_level,
            "burn_rate": burn_rate,
            "burn_rate_source": "utilization_proxy_plus_trend",
            "burn_level": burn_level,
            "overall_level": overall,
            "primary_channel": primary_channel,
            "escalation_channel": escalation_channel,
        }
        agent_rows.append(agent_row)

        if overall in {"warn", "critical"}:
            route = escalation_channel if overall == "critical" and escalation_channel else primary_channel
            escalations.append(
                {
                    "agent": agent,
                    "owner": owner_name,
                    "level": overall,
                    "route": route,
                    "reason": [
                        f"duration={dur_level}",
                        f"retry={ret_level}",
                        f"trend={trend_level}",
                        f"burn={burn_level}",
                    ],
                }
            )

    critical_count = sum(1 for r in agent_rows if r["overall_level"] == "critical")
    warn_count = sum(1 for r in agent_rows if r["overall_level"] == "warn")
    error_count = sum(1 for f in findings if f["severity"] == "error")

    status = "pass"
    if critical_count > 0 or error_count > 0:
        status = "fail"
    elif warn_count > 0:
        status = "warn"

    return {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase15_cross_agent_slo_burnrate_tracking",
        "status": status,
        "agent_count": len(agent_rows),
        "critical_count": critical_count,
        "warn_count": warn_count,
        "error_count": error_count,
        "findings": findings,
        "agents": agent_rows,
        "escalations": escalations,
    }


def render_md(report: dict[str, Any]) -> str:
    lines = [
        "# phase15 Cross-Agent SLO Burnrate Tracking",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Status: `{report['status']}`",
        f"- Agent Count: `{report['agent_count']}`",
        f"- Critical: `{report['critical_count']}`",
        f"- Warn: `{report['warn_count']}`",
        f"- Errors: `{report['error_count']}`",
        "",
        "## Agent Levels",
        "",
        "| Agent | Owner | Overall | Duration | Retry | Trend | Burn |",
        "|---|---|---|---|---|---|---|",
    ]
    for a in report["agents"]:
        lines.append(
            f"| {a['agent']} | {a['owner']} | {a['overall_level']} | {a['duration_level']} | {a['retry_level']} | {a['trend_level']} | {a['burn_level']} ({a['burn_rate']:.3f}) |"
        )
    lines.extend(
        [
            "",
            "## Escalations",
            "",
        ]
    )
    if not report["escalations"]:
        lines.append("- none")
    else:
        for e in report["escalations"]:
            lines.append(f"- `{e['agent']}` [{e['level']}] -> `{e['route']}` ({', '.join(e['reason'])})")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build phase15 cross-agent SLO tracking with burnrate signals and owner escalation routing.")
    p.add_argument("--snapshot-json", default="docs/runbooks/PHASE15_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json")
    p.add_argument("--trend-alert-json", default="docs/runbooks/PHASE15_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json")
    p.add_argument("--policy-json", default="config/phase15_cross_agent_slo_policy.json")
    p.add_argument("--out-json", default="reports/phase15/cross_agent_slo_burnrate_latest.json")
    p.add_argument("--out-md", default="reports/phase15/cross_agent_slo_burnrate_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 on fail status.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    snapshot = _read_json(Path(args.snapshot_json))
    trend_path = Path(args.trend_alert_json)
    trend = _read_json(trend_path) if trend_path.exists() else None
    policy = _read_json(Path(args.policy_json))
    report = build_report(snapshot=snapshot, trend_alert=trend, policy=policy)

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_md(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": report["status"],
                "critical_count": report["critical_count"],
                "warn_count": report["warn_count"],
                "error_count": report["error_count"],
            }
        )
    )
    if args.strict and report["status"] == "fail":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())






