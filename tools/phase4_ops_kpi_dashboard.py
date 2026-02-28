#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _latest_by_mtime(paths: list[Path]) -> Path | None:
    existing = [p for p in paths if p.exists()]
    if not existing:
        return None
    return max(existing, key=lambda p: p.stat().st_mtime)


def _collect_kpis(root: Path) -> dict[str, Any]:
    phase4 = root / "reports" / "phase4"

    flaky_trend_file = phase4 / "flaky_ci_trend.jsonl"
    flaky_latest = None
    if flaky_trend_file.exists():
        lines = [ln.strip() for ln in flaky_trend_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            try:
                flaky_latest = json.loads(lines[-1])
            except Exception:
                flaky_latest = None

    recovery_dirs = [p for p in (phase4 / "recovery_drills").glob("*") if p.is_dir()]
    recovery_summary = _latest_by_mtime([d / "summary.json" for d in recovery_dirs])
    recovery_data = _read_json(recovery_summary) if recovery_summary else None

    preflight_candidates = list((phase4 / "release_preflight").glob("*.json"))
    runbook_preflight = root / "docs" / "runbooks" / "PHASE4_RELEASE_PREFLIGHT_2026-03-01.json"
    if runbook_preflight.exists():
        preflight_candidates.append(runbook_preflight)
    release_preflight = _latest_by_mtime(preflight_candidates)
    release_data = _read_json(release_preflight) if release_preflight else None

    trace_candidates = [
        phase4 / "traceparent_audit_nightly.json",
        phase4 / "traceparent_audit_2026-02-28.json",
    ]
    trace_file = _latest_by_mtime(trace_candidates)
    trace_data = _read_json(trace_file) if trace_file else None

    shared_state_file = phase4 / "shared_state_contract_check.json"
    shared_state_data = _read_json(shared_state_file)

    kpis = {
        "generated_at_utc": _utc_now(),
        "kpis": {
            "flaky_ci": {
                "source": str(flaky_trend_file),
                "status": "unknown",
                "flaky_pct": None,
                "threshold_pct": 2.0,
            },
            "recovery_drill": {
                "source": str(recovery_summary) if recovery_summary else "",
                "status": "unknown",
                "fail_count": None,
                "dry_run": None,
            },
            "release_preflight": {
                "source": str(release_preflight) if release_preflight else "",
                "status": "unknown",
                "expected_tag": "v4.0.0-phase4-ready",
            },
            "traceparent_audit": {
                "source": str(trace_file) if trace_file else "",
                "status": "unknown",
            },
            "shared_state_contract": {
                "source": str(shared_state_file),
                "status": "unknown",
            },
        },
    }

    if flaky_latest:
        kpis["kpis"]["flaky_ci"]["flaky_pct"] = flaky_latest.get("flaky_pct")
        kpis["kpis"]["flaky_ci"]["threshold_pct"] = flaky_latest.get("threshold_pct", 2.0)
        kpis["kpis"]["flaky_ci"]["status"] = "pass" if flaky_latest.get("passes_threshold") else "fail"

    if recovery_data:
        kpis["kpis"]["recovery_drill"]["fail_count"] = recovery_data.get("fail_count")
        kpis["kpis"]["recovery_drill"]["dry_run"] = recovery_data.get("dry_run")
        kpis["kpis"]["recovery_drill"]["status"] = (
            "pass" if str(recovery_data.get("status", "")).upper() == "PASS" else "fail"
        )

    if release_data:
        kpis["kpis"]["release_preflight"]["expected_tag"] = release_data.get("expected_tag", "v4.0.0-phase4-ready")
        kpis["kpis"]["release_preflight"]["status"] = (
            "pass" if str(release_data.get("status", "")).upper() == "PASS" else "fail"
        )

    if trace_data:
        kpis["kpis"]["traceparent_audit"]["status"] = "pass" if trace_data.get("status") == "pass" else "fail"

    if shared_state_data:
        shared_ok = (
            shared_state_data.get("status") == "pass"
            or shared_state_data.get("valid") is True
            or shared_state_data.get("is_valid") is True
        )
        kpis["kpis"]["shared_state_contract"]["status"] = "pass" if shared_ok else "fail"

    statuses = [v.get("status") for v in kpis["kpis"].values()]
    if any(s == "fail" for s in statuses):
        overall = "fail"
    elif any(s == "unknown" for s in statuses):
        overall = "partial"
    elif statuses:
        overall = "pass"
    else:
        overall = "unknown"
    kpis["overall_status"] = overall
    return kpis


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Phase-4 Ops KPI dashboard from local evidence artifacts.")
    parser.add_argument("--root", default=".", help="Repo root (default: .)")
    parser.add_argument("--out-json", default="reports/phase4/kpi_dashboard_latest.json")
    parser.add_argument("--out-md", default="reports/phase4/kpi_dashboard_latest.md")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    data = _collect_kpis(root)
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Phase4 Ops KPI Dashboard",
        "",
        f"- Generated: {data['generated_at_utc']}",
        f"- Overall status: `{data['overall_status']}`",
        "",
        "| KPI | Status | Key Value | Source |",
        "|---|---|---|---|",
    ]
    flaky = data["kpis"]["flaky_ci"]
    lines.append(
        f"| Flaky CI | {flaky['status']} | {flaky.get('flaky_pct')}% (<= {flaky.get('threshold_pct')}%) | `{flaky['source']}` |"
    )
    recovery = data["kpis"]["recovery_drill"]
    lines.append(
        f"| Recovery Drill | {recovery['status']} | fail_count={recovery.get('fail_count')} dry_run={recovery.get('dry_run')} | `{recovery['source']}` |"
    )
    preflight = data["kpis"]["release_preflight"]
    lines.append(
        f"| Release Preflight | {preflight['status']} | expected_tag={preflight.get('expected_tag')} | `{preflight['source']}` |"
    )
    trace = data["kpis"]["traceparent_audit"]
    lines.append(f"| TRACEPARENT Audit | {trace['status']} | n/a | `{trace['source']}` |")
    shared = data["kpis"]["shared_state_contract"]
    lines.append(f"| Shared-State Contract | {shared['status']} | n/a | `{shared['source']}` |")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({"status": data["overall_status"], "out_json": str(out_json), "out_md": str(out_md)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
