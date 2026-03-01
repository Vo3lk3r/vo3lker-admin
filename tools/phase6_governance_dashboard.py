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
    if raw in {"pass", "ok", "success", "true", "baseline"}:
        return "pass"
    if raw in {"partial", "warn", "warning"}:
        return "partial"
    if raw in {"fail", "failed", "error", "false"}:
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


def _overall_rollup(phase_statuses: list[str]) -> str:
    return _phase_rollup(phase_statuses)


def _collect(default_root: Path) -> dict[str, Any]:
    p4_file = default_root / "reports" / "phase4" / "kpi_dashboard_latest.json"
    p5_eval_file = default_root / "docs" / "runbooks" / "PHASE5_EVAL_PASSRATE_SNAPSHOT_2026-03-01.json"
    p5_trace_file = default_root / "docs" / "runbooks" / "PHASE5_MULTICONTAINER_TRACE_SNAPSHOT_2026-03-01.json"
    p5_chaos_file = default_root / "docs" / "runbooks" / "PHASE5_CHAOS_RESILIENCE_SNAPSHOT_2026-03-01.json"
    p5_perf_file = default_root / "docs" / "runbooks" / "PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json"
    p5_readiness_file = default_root / "docs" / "runbooks" / "PHASE5_READINESS_GATE_SNAPSHOT_2026-03-01.json"

    p6_kpi_file = default_root / "docs" / "runbooks" / "PHASE6_KPI_FRAMEWORK_SNAPSHOT_2026-03-01.json"
    p6_runtime_file = default_root / "docs" / "runbooks" / "PHASE6_RUNTIME_RESILIENCE_REPORT_2026-03-01.json"
    p6_state_file = default_root / "docs" / "runbooks" / "PHASE6_SHARED_STATE_V2_CHECK_REPORT_2026-03-01.json"
    p6_profile_file = default_root / "docs" / "runbooks" / "PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.json"

    p4 = _read_json(p4_file)
    p5_eval = _read_json(p5_eval_file)
    p5_trace = _read_json(p5_trace_file)
    p5_chaos = _read_json(p5_chaos_file)
    p5_perf = _read_json(p5_perf_file)
    p5_readiness = _read_json(p5_readiness_file)
    p6_kpi = _read_json(p6_kpi_file)
    p6_runtime = _read_json(p6_runtime_file)
    p6_state = _read_json(p6_state_file)
    p6_profile = _read_json(p6_profile_file)

    phase4_signals = {
        "ops_kpi_dashboard": {
            "status": _norm_status((p4 or {}).get("overall_status")),
            "source": str(p4_file).replace("\\", "/"),
            "details": {
                "overall_status_raw": (p4 or {}).get("overall_status"),
                "generated_at_utc": (p4 or {}).get("generated_at_utc"),
            },
        }
    }

    phase5_signals = {
        "eval_passrate": {
            "status": "pass" if bool((p5_eval or {}).get("meets_threshold")) else _norm_status((p5_eval or {}).get("status")),
            "source": str(p5_eval_file).replace("\\", "/"),
            "details": {
                "pass_rate_percent": (p5_eval or {}).get("pass_rate_percent"),
                "min_pass_rate_percent": (p5_eval or {}).get("min_pass_rate_percent"),
                "meets_threshold": (p5_eval or {}).get("meets_threshold"),
            },
        },
        "multicontainer_trace": {
            "status": _norm_status((p5_trace or {}).get("status")),
            "source": str(p5_trace_file).replace("\\", "/"),
            "details": {"service_count": len((p5_trace or {}).get("services", [])) if isinstance((p5_trace or {}).get("services"), list) else None},
        },
        "chaos_resilience": {
            "status": _norm_status((p5_chaos or {}).get("status")),
            "source": str(p5_chaos_file).replace("\\", "/"),
            "details": {
                "scenario_count": (p5_chaos or {}).get("scenario_count"),
                "fail_count": (p5_chaos or {}).get("fail_count"),
            },
        },
        "agent_performance_budget": {
            "status": _norm_status((p5_perf or {}).get("status")),
            "source": str(p5_perf_file).replace("\\", "/"),
            "details": {"violation_count": (p5_perf or {}).get("violation_count")},
        },
        "readiness_gate": {
            "status": _norm_status((p5_readiness or {}).get("status")),
            "source": str(p5_readiness_file).replace("\\", "/"),
            "details": {
                "fail_count": (p5_readiness or {}).get("fail_count"),
                "check_count": (p5_readiness or {}).get("check_count"),
            },
        },
    }

    phase6_signals = {
        "kpi_framework": {
            "status": _norm_status((p6_kpi or {}).get("status")),
            "source": str(p6_kpi_file).replace("\\", "/"),
            "details": {
                "framework_version": (p6_kpi or {}).get("framework_version"),
                "kpi_count": len((p6_kpi or {}).get("kpis", [])) if isinstance((p6_kpi or {}).get("kpis"), list) else None,
            },
        },
        "runtime_resilience": {
            "status": _norm_status((p6_runtime or {}).get("status")),
            "source": str(p6_runtime_file).replace("\\", "/"),
            "details": {"fail_count": (p6_runtime or {}).get("fail_count")},
        },
        "shared_state_v2": {
            "status": "pass" if (p6_state or {}).get("valid") is True else _norm_status((p6_state or {}).get("status")),
            "source": str(p6_state_file).replace("\\", "/"),
            "details": {"valid": (p6_state or {}).get("valid"), "errors": (p6_state or {}).get("errors")},
        },
        "eval_profile_impact": {
            "status": "pass" if (p6_profile or {}).get("valid") is True else _norm_status((p6_profile or {}).get("status")),
            "source": str(p6_profile_file).replace("\\", "/"),
            "details": {"valid": (p6_profile or {}).get("valid"), "errors": (p6_profile or {}).get("errors")},
        },
    }

    phase4_status = _phase_rollup([s["status"] for s in phase4_signals.values()])
    phase5_status = _phase_rollup([s["status"] for s in phase5_signals.values()])
    phase6_status = _phase_rollup([s["status"] for s in phase6_signals.values()])
    overall_status = _overall_rollup([phase4_status, phase5_status, phase6_status])

    return {
        "timestamp_utc": _utc_now(),
        "schema_version": "1.0",
        "dashboard": "phase6_governance_e2e",
        "overall_status": overall_status,
        "phases": {
            "phase4": {"status": phase4_status, "signals": phase4_signals},
            "phase5": {"status": phase5_status, "signals": phase5_signals},
            "phase6": {"status": phase6_status, "signals": phase6_signals},
        },
    }


def _render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase6 Governance Dashboard",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Phase | Status | Signal Count |",
        "|---|---|---|",
    ]
    for phase_name in ("phase4", "phase5", "phase6"):
        phase = report["phases"][phase_name]
        lines.append(f"| {phase_name} | {phase['status']} | {len(phase['signals'])} |")
    lines.append("")
    lines.append("## Signals")
    lines.append("")
    lines.append("| Phase | Signal | Status | Source |")
    lines.append("|---|---|---|---|")
    for phase_name in ("phase4", "phase5", "phase6"):
        for signal_name, signal in report["phases"][phase_name]["signals"].items():
            lines.append(f"| {phase_name} | {signal_name} | {signal['status']} | `{signal['source']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build consolidated governance dashboard across Phase 4/5/6 signals.")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-json", default="reports/phase6/governance_dashboard_latest.json")
    parser.add_argument("--out-md", default="reports/phase6/governance_dashboard_latest.md")
    parser.add_argument("--strict", action="store_true", help="Fail if any signal status is unknown or fail.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    report = _collect(repo_root)

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(report), encoding="utf-8")

    strict_fail = False
    if args.strict:
        for phase in report["phases"].values():
            for signal in phase["signals"].values():
                if signal["status"] in {"unknown", "fail"}:
                    strict_fail = True
                    break
            if strict_fail:
                break
    print(json.dumps({"overall_status": report["overall_status"], "strict_fail": strict_fail}))
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
