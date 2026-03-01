#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_decision_ids(path: Path) -> set[str]:
    ids: set[str] = set()
    if not path.exists():
        return ids
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        decision_id = str(obj.get("id", "")).strip()
        if decision_id:
            ids.add(decision_id)
    return ids


def _required_evidence() -> list[tuple[str, str]]:
    return [
        ("P5-01 kickoff acceptance", "docs/runbooks/PHASE5_KICKOFF_ACCEPTANCE_2026-03-01.md"),
        ("P5-02 eval passrate acceptance", "docs/runbooks/PHASE5_EVAL_PASSRATE_ACCEPTANCE_2026-03-01.md"),
        ("P5-03 semantic robustness acceptance", "docs/runbooks/PHASE5_SEMANTIC_ROBUSTNESS_ACCEPTANCE_2026-03-01.md"),
        ("P5-04 evaluator profile acceptance", "docs/runbooks/PHASE5_EVALUATOR_PROFILE_ACCEPTANCE_2026-03-01.md"),
        ("P5-05 verify feedback acceptance", "docs/runbooks/PHASE5_VERIFY_EVAL_FEEDBACK_ACCEPTANCE_2026-03-01.md"),
        ("P5-06 multicontainer trace acceptance", "docs/runbooks/PHASE5_MULTICONTAINER_TRACE_ACCEPTANCE_2026-03-01.md"),
        ("P5-07 agent test suite acceptance", "docs/runbooks/PHASE5_AGENT_TEST_SUITE_ACCEPTANCE_2026-03-01.md"),
        ("P5-08 chaos resilience acceptance", "docs/runbooks/PHASE5_CHAOS_RESILIENCE_ACCEPTANCE_2026-03-01.md"),
        ("P5-09 performance budget acceptance", "docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_ACCEPTANCE_2026-03-01.md"),
        ("P5-10 readiness report", "docs/runbooks/PHASE5_READINESS_REPORT_2026-03-01.md"),
        ("Phase-6 entry criteria", "docs/runbooks/PHASE6_ENTRY_CRITERIA_2026-03-01.md"),
    ]


def run_gate(*, repo_root: Path, required_decision_id: str) -> dict:
    checks: list[dict] = []
    fail_count = 0

    for label, rel_path in _required_evidence():
        target = repo_root / rel_path
        ok = target.exists()
        if not ok:
            fail_count += 1
        checks.append(
            {
                "check": label,
                "status": "pass" if ok else "fail",
                "path": rel_path,
            }
        )

    decision_ids = _read_decision_ids(repo_root / "governance/decisions.jsonl")
    decision_ok = required_decision_id in decision_ids
    if not decision_ok:
        fail_count += 1
    checks.append(
        {
            "check": "Decision ledger contains phase5 go/no-go record",
            "status": "pass" if decision_ok else "fail",
            "path": "governance/decisions.jsonl",
            "required_decision_id": required_decision_id,
        }
    )

    return {
        "generated_at_utc": _utc_now(),
        "status": "PASS" if fail_count == 0 else "FAIL",
        "fail_count": fail_count,
        "check_count": len(checks),
        "checks": checks,
    }


def _render_markdown(report: dict) -> str:
    lines = [
        "# Phase5 Readiness Gate Snapshot",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Status: `{report['status']}`",
        f"- Checks: `{report['check_count']}`",
        f"- Fails: `{report['fail_count']}`",
        "",
        "## Checks",
        "",
        "| Check | Status | Evidence |",
        "|---|---|---|",
    ]
    for item in report["checks"]:
        lines.append(f"| {item['check']} | {item['status']} | `{item['path']}` |")
    lines.append("")
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase-5 readiness gate validator.")
    parser.add_argument("--repo-root", default=".", help="Repository root path.")
    parser.add_argument(
        "--required-decision-id",
        default="DEC-2026-03-01-019",
        help="Decision ID that must be present in governance ledger.",
    )
    parser.add_argument(
        "--out-json",
        default="reports/phase5/readiness_gate_latest.json",
        help="Output JSON path.",
    )
    parser.add_argument(
        "--out-md",
        default="reports/phase5/readiness_gate_latest.md",
        help="Output markdown path.",
    )
    parser.add_argument("--strict", action="store_true", help="Return exit code 10 when gate fails.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    report = run_gate(repo_root=repo_root, required_decision_id=args.required_decision_id)

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_markdown(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": report["status"],
                "fail_count": report["fail_count"],
                "out_json": str(out_json),
                "out_md": str(out_md),
            }
        )
    )

    if args.strict and report["status"] != "PASS":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
