#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_severity(value: str) -> str:
    v = value.strip().upper()
    if v not in {"SEV1", "SEV2", "SEV3", "SEV4"}:
        raise ValueError("severity must be one of SEV1, SEV2, SEV3, SEV4")
    return v


def _parse_channels(raw: str) -> list[str]:
    channels = [x.strip() for x in raw.split(",") if x.strip()]
    if not channels:
        return ["ops-bridge"]
    return channels


def _build_payload(
    *,
    incident_id: str,
    severity: str,
    summary: str,
    impact: str,
    eta_minutes: int,
    channels: list[str],
) -> dict:
    now = _utc_now()
    return {
        "schema_version": "1.0",
        "generated_at_utc": now,
        "incident": {
            "incident_id": incident_id,
            "severity": severity,
            "summary": summary,
            "impact": impact,
            "eta_minutes": eta_minutes,
            "channels": channels,
            "status": "INVESTIGATING",
        },
        "messages": {
            "ops_initial": (
                f"[{incident_id}] {severity} INVESTIGATING - {summary}. "
                f"Impact: {impact}. ETA update in {eta_minutes} min. "
                f"Channels: {', '.join(channels)}."
            ),
            "stakeholder_initial": (
                f"Incident {incident_id} ({severity}) detected. "
                f"We are investigating impact: {impact}. "
                f"Next update in {eta_minutes} minutes."
            ),
            "stakeholder_recovery": (
                f"Incident {incident_id} is RECOVERING. "
                "Mitigations are active and service stability is improving."
            ),
            "closure": (
                f"Incident {incident_id} RESOLVED. "
                "Post-incident review and action items will follow in the runbook."
            ),
        },
    }


def _render_md(payload: dict) -> str:
    inc = payload["incident"]
    msg = payload["messages"]
    lines = [
        "# Phase6 Incident Communication Pack",
        "",
        f"- Generated (UTC): `{payload['generated_at_utc']}`",
        f"- Incident ID: `{inc['incident_id']}`",
        f"- Severity: `{inc['severity']}`",
        f"- Status: `{inc['status']}`",
        f"- Impact: `{inc['impact']}`",
        f"- ETA Update (min): `{inc['eta_minutes']}`",
        f"- Channels: `{', '.join(inc['channels'])}`",
        "",
        "## Messages",
        "",
        "### Ops Initial",
        msg["ops_initial"],
        "",
        "### Stakeholder Initial",
        msg["stakeholder_initial"],
        "",
        "### Stakeholder Recovery",
        msg["stakeholder_recovery"],
        "",
        "### Closure",
        msg["closure"],
        "",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate incident escalation communication pack for Phase 6 operations.")
    parser.add_argument("--incident-id", required=True)
    parser.add_argument("--severity", default="SEV2")
    parser.add_argument("--summary", required=True)
    parser.add_argument("--impact", required=True)
    parser.add_argument("--eta-minutes", type=int, default=30)
    parser.add_argument("--channels", default="ops-bridge")
    parser.add_argument("--out-json", default="reports/phase6/incident_comms_pack.json")
    parser.add_argument("--out-md", default="reports/phase6/incident_comms_pack.md")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    severity = _norm_severity(args.severity)
    eta = max(int(args.eta_minutes), 1)
    channels = _parse_channels(args.channels)
    payload = _build_payload(
        incident_id=args.incident_id,
        severity=severity,
        summary=args.summary.strip(),
        impact=args.impact.strip(),
        eta_minutes=eta,
        channels=channels,
    )

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(payload), encoding="utf-8")
    print(json.dumps({"incident_id": args.incident_id, "severity": severity, "out_json": str(out_json), "out_md": str(out_md)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
