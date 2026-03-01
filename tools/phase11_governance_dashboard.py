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


def _kpi_delta(phase10: dict[str, Any] | None, phase11: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {"comparisons": [], "status": "unknown"}
    if not phase10 or not phase11:
        return result

    p9_by = {str(x.get("name")): x for x in phase10.get("kpis", []) if isinstance(x, dict)}
    p10_by = {str(x.get("name")): x for x in phase11.get("kpis", []) if isinstance(x, dict)}
    comparisons: list[dict[str, Any]] = []
    status = "pass"
    for name, p10 in p10_by.items():
        p9 = p9_by.get(name)
        if not p9:
            comparisons.append({"kpi": name, "status": "unknown", "reason": "missing_in_phase10"})
            status = "partial"
            continue
        if "target" in p10 and "target" in p9:
            delta = float(p10["target"]) - float(p9["target"])
            stricter = delta >= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase10_target": p9["target"],
                    "phase11_target": p10["target"],
                    "delta": round(delta, 4),
                    "stricter_or_equal": stricter,
                }
            )
            if not stricter:
                status = "fail"
        elif "target_max" in p10 and "target_max" in p9:
            delta = float(p10["target_max"]) - float(p9["target_max"])
            stricter = delta <= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase10_target_max": p9["target_max"],
                    "phase11_target_max": p10["target_max"],
                    "delta": round(delta, 4),
                    "stricter_or_equal": stricter,
                }
            )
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
    p10_dashboard = _read_json(root / "docs/runbooks/PHASE10_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")
    p11_kpi_targets = _read_json(root / "docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p10_kpi_baseline = _read_json(root / "docs/runbooks/PHASE10_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p11_entry_gate = _read_json(root / "docs/runbooks/PHASE11_ENTRY_GATE_SNAPSHOT_2026-03-01.json")
    p10_midterm = _read_json(root / "docs/runbooks/PHASE10_MIDTERM_READINESS_REVIEW_2026-03-01.json")

    phase10_ref_status = _norm_status((p10_dashboard or {}).get("overall_status"))
    entry_gate_status = _norm_status((p11_entry_gate or {}).get("overall_decision"))
    midterm_status = _norm_status((p10_midterm or {}).get("overall_decision"))
    kpi_delta = _kpi_delta(p10_kpi_baseline, p11_kpi_targets)
    kpi_delta_status = _norm_status(kpi_delta.get("status"))

    phase11_signals = {
        "entry_gate": {
            "status": entry_gate_status,
            "source": str((root / "docs/runbooks/PHASE11_ENTRY_GATE_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_decision": (p11_entry_gate or {}).get("overall_decision")},
        },
        "kpi_targets_approved": {
            "status": "pass" if (p11_kpi_targets or {}).get("framework_version") == "phase11_kpi_v1" else "fail",
            "source": str((root / "docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {
                "framework_version": (p11_kpi_targets or {}).get("framework_version"),
                "kpi_count": len((p11_kpi_targets or {}).get("kpis", []))
                if isinstance((p11_kpi_targets or {}).get("kpis"), list)
                else None,
            },
        },
        "kpi_delta_vs_phase10": {
            "status": kpi_delta_status,
            "source": str((root / "docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": kpi_delta,
        },
        "phase10_reference_dashboard": {
            "status": phase10_ref_status,
            "source": str((root / "docs/runbooks/PHASE10_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_status": (p10_dashboard or {}).get("overall_status")},
        },
        "phase10_midterm_reference": {
            "status": midterm_status,
            "source": str((root / "docs/runbooks/PHASE10_MIDTERM_READINESS_REVIEW_2026-03-01.json")).replace("\\", "/"),
            "details": {
                "overall_decision": (p10_midterm or {}).get("overall_decision"),
                "risk_count": (p10_midterm or {}).get("risk_count"),
                "blocking_fail_count": (p10_midterm or {}).get("blocking_fail_count"),
            },
        },
    }

    phase11_status = _phase_rollup([s["status"] for s in phase11_signals.values()])
    overall_status = _phase_rollup([phase10_ref_status, phase11_status])
    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "dashboard": "phase11_governance_trend",
        "overall_status": overall_status,
        "phases": {
            "phase10_reference": {"status": phase10_ref_status},
            "phase11": {"status": phase11_status, "signals": phase11_signals},
        },
    }


def render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase11 Governance Dashboard",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Phase | Status |",
        "|---|---|",
        f"| phase10_reference | {report['phases']['phase10_reference']['status']} |",
        f"| phase11 | {report['phases']['phase11']['status']} |",
        "",
        "## Phase11 Signals",
        "",
        "| Signal | Status | Source |",
        "|---|---|---|",
    ]
    for name, sig in report["phases"]["phase11"]["signals"].items():
        lines.append(f"| {name} | {sig['status']} | `{sig['source']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build Phase11 governance dashboard with trend comparison versus Phase10 baselines.")
    p.add_argument("--repo-root", default=".")
    p.add_argument("--out-json", default="reports/phase11/governance_dashboard_latest.json")
    p.add_argument("--out-md", default="reports/phase11/governance_dashboard_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 if any Phase11 signal is fail or unknown.")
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
        for sig in report["phases"]["phase11"]["signals"].values():
            if sig["status"] in {"fail", "unknown"}:
                strict_fail = True
                break
    print(json.dumps({"overall_status": report["overall_status"], "strict_fail": strict_fail}))
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())

