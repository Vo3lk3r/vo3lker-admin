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


def _kpi_delta(phase8: dict[str, Any] | None, phase9: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {"comparisons": [], "status": "unknown"}
    if not phase8 or not phase9:
        return result

    p8_by = {str(x.get("name")): x for x in phase8.get("kpis", []) if isinstance(x, dict)}
    p9_by = {str(x.get("name")): x for x in phase9.get("kpis", []) if isinstance(x, dict)}
    comparisons: list[dict[str, Any]] = []
    status = "pass"
    for name, p9 in p9_by.items():
        p8 = p8_by.get(name)
        if not p8:
            comparisons.append({"kpi": name, "status": "unknown", "reason": "missing_in_phase8"})
            status = "partial"
            continue
        if "target" in p9 and "target" in p8:
            delta = float(p9["target"]) - float(p8["target"])
            stricter = delta >= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase8_target": p8["target"],
                    "phase9_target": p9["target"],
                    "delta": round(delta, 4),
                    "stricter_or_equal": stricter,
                }
            )
            if not stricter:
                status = "fail"
        elif "target_max" in p9 and "target_max" in p8:
            delta = float(p9["target_max"]) - float(p8["target_max"])
            stricter = delta <= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase8_target_max": p8["target_max"],
                    "phase9_target_max": p9["target_max"],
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
    p8_dashboard = _read_json(root / "docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")
    p9_kpi_targets = _read_json(root / "docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p8_kpi_baseline = _read_json(root / "docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    p9_entry_gate = _read_json(root / "docs/runbooks/PHASE9_ENTRY_GATE_SNAPSHOT_2026-03-01.json")
    p8_midterm = _read_json(root / "docs/runbooks/PHASE8_MIDTERM_READINESS_REVIEW_2026-03-01.json")

    phase8_ref_status = _norm_status((p8_dashboard or {}).get("overall_status"))
    entry_gate_status = _norm_status((p9_entry_gate or {}).get("overall_decision"))
    midterm_status = _norm_status((p8_midterm or {}).get("overall_decision"))
    kpi_delta = _kpi_delta(p8_kpi_baseline, p9_kpi_targets)
    kpi_delta_status = _norm_status(kpi_delta.get("status"))

    phase9_signals = {
        "entry_gate": {
            "status": entry_gate_status,
            "source": str((root / "docs/runbooks/PHASE9_ENTRY_GATE_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_decision": (p9_entry_gate or {}).get("overall_decision")},
        },
        "kpi_targets_approved": {
            "status": "pass" if (p9_kpi_targets or {}).get("framework_version") == "phase9_kpi_v1" else "fail",
            "source": str((root / "docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {
                "framework_version": (p9_kpi_targets or {}).get("framework_version"),
                "kpi_count": len((p9_kpi_targets or {}).get("kpis", []))
                if isinstance((p9_kpi_targets or {}).get("kpis"), list)
                else None,
            },
        },
        "kpi_delta_vs_phase8": {
            "status": kpi_delta_status,
            "source": str((root / "docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": kpi_delta,
        },
        "phase8_reference_dashboard": {
            "status": phase8_ref_status,
            "source": str((root / "docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_status": (p8_dashboard or {}).get("overall_status")},
        },
        "phase8_midterm_reference": {
            "status": midterm_status,
            "source": str((root / "docs/runbooks/PHASE8_MIDTERM_READINESS_REVIEW_2026-03-01.json")).replace("\\", "/"),
            "details": {
                "overall_decision": (p8_midterm or {}).get("overall_decision"),
                "risk_count": (p8_midterm or {}).get("risk_count"),
                "blocking_fail_count": (p8_midterm or {}).get("blocking_fail_count"),
            },
        },
    }

    phase9_status = _phase_rollup([s["status"] for s in phase9_signals.values()])
    overall_status = _phase_rollup([phase8_ref_status, phase9_status])
    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "dashboard": "phase9_governance_trend",
        "overall_status": overall_status,
        "phases": {
            "phase8_reference": {"status": phase8_ref_status},
            "phase9": {"status": phase9_status, "signals": phase9_signals},
        },
    }


def render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase9 Governance Dashboard",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Phase | Status |",
        "|---|---|",
        f"| phase8_reference | {report['phases']['phase8_reference']['status']} |",
        f"| phase9 | {report['phases']['phase9']['status']} |",
        "",
        "## Phase9 Signals",
        "",
        "| Signal | Status | Source |",
        "|---|---|---|",
    ]
    for name, sig in report["phases"]["phase9"]["signals"].items():
        lines.append(f"| {name} | {sig['status']} | `{sig['source']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build Phase9 governance dashboard with trend comparison versus Phase8 baselines.")
    p.add_argument("--repo-root", default=".")
    p.add_argument("--out-json", default="reports/phase9/governance_dashboard_latest.json")
    p.add_argument("--out-md", default="reports/phase9/governance_dashboard_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 if any Phase9 signal is fail or unknown.")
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
        for sig in report["phases"]["phase9"]["signals"].values():
            if sig["status"] in {"fail", "unknown"}:
                strict_fail = True
                break
    print(json.dumps({"overall_status": report["overall_status"], "strict_fail": strict_fail}))
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
