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


def _kpi_delta(phase13: dict[str, Any] | None, phase14: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {"comparisons": [], "status": "unknown"}
    if not phase13 or not phase14:
        return result

    phase13_by = {str(x.get("name")): x for x in phase13.get("kpis", []) if isinstance(x, dict)}
    phase14_by = {str(x.get("name")): x for x in phase14.get("kpis", []) if isinstance(x, dict)}
    comparisons: list[dict[str, Any]] = []
    status = "pass"
    for name, phase14_kpi in phase14_by.items():
        phase13_kpi = phase13_by.get(name)
        if not phase13_kpi:
            comparisons.append({"kpi": name, "status": "unknown", "reason": "missing_in_phase13"})
            status = "partial"
            continue
        if "target" in phase14_kpi and "target" in phase13_kpi:
            delta = float(phase14_kpi["target"]) - float(phase13_kpi["target"])
            stricter = delta >= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase13_target": phase13_kpi["target"],
                    "phase14_target": phase14_kpi["target"],
                    "delta": round(delta, 4),
                    "stricter_or_equal": stricter,
                }
            )
            if not stricter:
                status = "fail"
        elif "target_max" in phase14_kpi and "target_max" in phase13_kpi:
            delta = float(phase14_kpi["target_max"]) - float(phase13_kpi["target_max"])
            stricter = delta <= 0
            comparisons.append(
                {
                    "kpi": name,
                    "phase13_target_max": phase13_kpi["target_max"],
                    "phase14_target_max": phase14_kpi["target_max"],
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
    phase13_dashboard = _read_json(root / "docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")
    phase14_kpi_targets = _read_json(root / "docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    phase13_kpi_baseline = _read_json(root / "docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json")
    phase14_entry_gate = _read_json(root / "docs/runbooks/PHASE14_ENTRY_GATE_SNAPSHOT_2026-03-01.json")
    phase13_midterm = _read_json(root / "docs/runbooks/PHASE13_MIDTERM_READINESS_REVIEW_2026-03-01.json")

    phase13_ref_status = _norm_status((phase13_dashboard or {}).get("overall_status"))
    entry_gate_status = _norm_status((phase14_entry_gate or {}).get("overall_decision"))
    midterm_status = _norm_status((phase13_midterm or {}).get("overall_decision"))
    kpi_delta = _kpi_delta(phase13_kpi_baseline, phase14_kpi_targets)
    kpi_delta_status = _norm_status(kpi_delta.get("status"))

    phase14_signals = {
        "entry_gate": {
            "status": entry_gate_status,
            "source": str((root / "docs/runbooks/PHASE14_ENTRY_GATE_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {"overall_decision": (phase14_entry_gate or {}).get("overall_decision")},
        },
        "kpi_targets_approved": {
            "status": "pass" if (phase14_kpi_targets or {}).get("framework_version") == "phase14_kpi_v1" else "fail",
            "source": str((root / "docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": {
                "framework_version": (phase14_kpi_targets or {}).get("framework_version"),
                "kpi_count": len((phase14_kpi_targets or {}).get("kpis", []))
                if isinstance((phase14_kpi_targets or {}).get("kpis"), list)
                else None,
            },
        },
        "kpi_delta_vs_phase13": {
            "status": kpi_delta_status,
            "source": str((root / "docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json")).replace("\\", "/"),
            "details": kpi_delta,
        },
        "phase13_reference_dashboard": {
            "status": phase13_ref_status,
            "source": str((root / "docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")).replace(
                "\\", "/"
            ),
            "details": {"overall_status": (phase13_dashboard or {}).get("overall_status")},
        },
        "phase13_midterm_reference": {
            "status": midterm_status,
            "source": str((root / "docs/runbooks/PHASE13_MIDTERM_READINESS_REVIEW_2026-03-01.json")).replace(
                "\\", "/"
            ),
            "details": {
                "overall_decision": (phase13_midterm or {}).get("overall_decision"),
                "risk_count": (phase13_midterm or {}).get("risk_count"),
                "blocking_fail_count": (phase13_midterm or {}).get("blocking_fail_count"),
            },
        },
    }

    phase14_status = _phase_rollup([s["status"] for s in phase14_signals.values()])
    overall_status = _phase_rollup([phase13_ref_status, phase14_status])
    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "dashboard": "phase14_governance_trend",
        "overall_status": overall_status,
        "phases": {
            "phase13_reference": {"status": phase13_ref_status},
            "phase14": {"status": phase14_status, "signals": phase14_signals},
        },
    }


def render_md(report: dict[str, Any]) -> str:
    lines = [
        "# phase14 Governance Dashboard",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Phase | Status |",
        "|---|---|",
        f"| phase13_reference | {report['phases']['phase13_reference']['status']} |",
        f"| phase14 | {report['phases']['phase14']['status']} |",
        "",
        "## phase14 Signals",
        "",
        "| Signal | Status | Source |",
        "|---|---|---|",
    ]
    for name, sig in report["phases"]["phase14"]["signals"].items():
        lines.append(f"| {name} | {sig['status']} | `{sig['source']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Build phase14 governance dashboard with trend comparison versus phase13 baselines."
    )
    p.add_argument("--repo-root", default=".")
    p.add_argument("--out-json", default="reports/phase14/governance_dashboard_latest.json")
    p.add_argument("--out-md", default="reports/phase14/governance_dashboard_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 if any phase14 signal is fail or unknown.")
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
        for sig in report["phases"]["phase14"]["signals"].values():
            if sig["status"] in {"fail", "unknown"}:
                strict_fail = True
                break
    print(json.dumps({"overall_status": report["overall_status"], "strict_fail": strict_fail}))
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())

