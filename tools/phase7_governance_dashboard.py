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


def _norm_status(value: Any) -> str:
    if value is None:
        return "unknown"
    raw = str(value).strip().lower()
    if raw in {"pass", "ok", "success", "true", "go", "approved"}:
        return "pass"
    if raw in {"partial", "warn", "warning", "go_with_risks"}:
        return "partial"
    if raw in {"fail", "failed", "error", "false", "no_go"}:
        return "fail"
    return "unknown"


def _phase_rollup(statuses: list[str]) -> str:
    if not statuses:
        return "unknown"
    if any(s == "fail" for s in statuses):
        return "fail"
    if any(s == "partial" for s in statuses):
        return "partial"
    if any(s == "unknown" for s in statuses):
        return "partial"
    return "pass"


def _kpi_delta(phase6: dict[str, Any] | None, phase7: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {"comparisons": [], "status": "unknown"}
    if not phase6 or not phase7:
        return result

    p6_by = {str(x.get("name")): x for x in phase6.get("kpis", []) if isinstance(x, dict)}
    p7_by = {str(x.get("name")): x for x in phase7.get("kpis", []) if isinstance(x, dict)}
    comparisons: list[dict[str, Any]] = []
    status = "pass"
    for name, p7 in p7_by.items():
        p6 = p6_by.get(name)
        if not p6:
            comparisons.append({"kpi": name, "status": "unknown", "reason": "missing_in_phase6"})
            status = "partial"
            continue
        if "target" in p7 and "target" in p6:
            delta = float(p7["target"]) - float(p6["target"])
            stricter = delta >= 0
            comparisons.append({"kpi": name, "phase6_target": p6["target"], "phase7_target": p7["target"], "delta": round(delta, 4), "stricter_or_equal": stricter})
            if not stricter:
                status = "fail"
        elif "target_max" in p7 and "target_max" in p6:
            delta = float(p7["target_max"]) - float(p6["target_max"])
            stricter = delta <= 0
            comparisons.append({"kpi": name, "phase6_target_max": p6["target_max"], "phase7_target_max": p7["target_max"], "delta": round(delta, 4), "stricter_or_equal": stricter})
            if not stricter:
                status = "fail"
        else:
            comparisons.append({"kpi": name, "status": "unknown", "reason": "incompatible_schema"})
            if status != "fail":
                status = "partial"
    result["comparisons"] = comparisons
    result["status"] = status
    return result


def collect(root: Path) -> dict[str, Any]:
    p6_dashboard = _read_json(root / "docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")
    p7_kpi_targets = _read_json(root / "docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p6_kpi_baseline = _read_json(root / "docs/runbooks/PHASE6_KPI_FRAMEWORK_SNAPSHOT_2026-03-01.json")
    p7_entry_gate = _read_json(root / "docs/runbooks/PHASE7_ENTRY_GATE_SNAPSHOT_2026-03-01.json")
    p6_trend_alert = _read_json(root / "docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json")

    phase6_ref_status = _norm_status((p6_dashboard or {}).get("overall_status"))
    entry_gate_status = _norm_status((p7_entry_gate or {}).get("overall_decision"))
    trend_alert_status = _norm_status((p6_trend_alert or {}).get("status"))
    kpi_delta = _kpi_delta(p6_kpi_baseline, p7_kpi_targets)
    kpi_delta_status = _norm_status(kpi_delta.get("status"))

    phase7_signals = {
        "entry_gate": {
            "status": entry_gate_status,
            "source": str((root / "docs/runbooks/PHASE7_ENTRY_GATE_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_decision": (p7_entry_gate or {}).get("overall_decision")},
        },
        "kpi_targets_approved": {
            "status": "pass" if (p7_kpi_targets or {}).get("framework_version") == "phase7_kpi_v1" else "fail",
            "source": str((root / "docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"framework_version": (p7_kpi_targets or {}).get("framework_version"), "kpi_count": len((p7_kpi_targets or {}).get("kpis", [])) if isinstance((p7_kpi_targets or {}).get("kpis"), list) else None},
        },
        "kpi_delta_vs_phase6": {
            "status": kpi_delta_status,
            "source": str((root / "docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": kpi_delta,
        },
        "phase6_reference_dashboard": {
            "status": phase6_ref_status,
            "source": str((root / "docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_status": (p6_dashboard or {}).get("overall_status")},
        },
        "performance_trend_alert_reference": {
            "status": trend_alert_status,
            "source": str((root / "docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json")).replace("\\", "/"),
            "details": {"status": (p6_trend_alert or {}).get("status"), "warn_count": (p6_trend_alert or {}).get("warn_count"), "critical_count": (p6_trend_alert or {}).get("critical_count")},
        },
    }

    phase7_status = _phase_rollup([s["status"] for s in phase7_signals.values()])
    overall_status = _phase_rollup([phase6_ref_status, phase7_status])
    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "dashboard": "phase7_governance_trend",
        "overall_status": overall_status,
        "phases": {
            "phase6_reference": {"status": phase6_ref_status},
            "phase7": {"status": phase7_status, "signals": phase7_signals},
        },
    }


def render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase7 Governance Dashboard",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Phase | Status |",
        "|---|---|",
        f"| phase6_reference | {report['phases']['phase6_reference']['status']} |",
        f"| phase7 | {report['phases']['phase7']['status']} |",
        "",
        "## Phase7 Signals",
        "",
        "| Signal | Status | Source |",
        "|---|---|---|",
    ]
    for name, sig in report["phases"]["phase7"]["signals"].items():
        lines.append(f"| {name} | {sig['status']} | `{sig['source']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build Phase7 governance dashboard with trend comparison versus Phase6 baselines.")
    p.add_argument("--repo-root", default=".")
    p.add_argument("--out-json", default="reports/phase7/governance_dashboard_latest.json")
    p.add_argument("--out-md", default="reports/phase7/governance_dashboard_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 if any Phase7 signal is fail or unknown.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = collect(Path(args.repo_root).resolve())
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_md(report), encoding="utf-8")

    strict_fail = False
    if args.strict:
        for sig in report["phases"]["phase7"]["signals"].values():
            if sig["status"] in {"fail", "unknown"}:
                strict_fail = True
                break
    print(json.dumps({"overall_status": report["overall_status"], "strict_fail": strict_fail}))
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
