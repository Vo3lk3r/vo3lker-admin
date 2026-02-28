#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _contains(path: Path, needle: str) -> bool:
    if not path.exists():
        return False
    return needle in path.read_text(encoding="utf-8", errors="ignore")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Phase-4 release preflight checks for v4.0.0-phase4-ready")
    p.add_argument("--expected-tag", default="v4.0.0-phase4-ready")
    p.add_argument("--readiness-report", default="docs/runbooks/PHASE4_READINESS_REPORT_2026-02-28.md")
    p.add_argument("--release-readiness", default="docs/runbooks/PHASE4_RELEASE_READINESS_2026-02-28.md")
    p.add_argument("--release-notes", default="docs/RELEASE_NOTES_PHASE4_READY_2026-02-28.md")
    p.add_argument("--decision-ledger", default="governance/decisions.jsonl")
    p.add_argument("--require-decision-id", default="DEC-2026-02-28-009")
    p.add_argument("--out-json", default="reports/phase4/release_preflight/latest.json")
    p.add_argument("--out-md", default="reports/phase4/release_preflight/latest.md")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    readiness_report = Path(args.readiness_report)
    release_readiness = Path(args.release_readiness)
    release_notes = Path(args.release_notes)
    decision_ledger = Path(args.decision_ledger)

    checks: list[dict[str, Any]] = []

    def add_check(name: str, ok: bool, details: str) -> None:
        checks.append({"name": name, "ok": ok, "details": details})

    add_check(
        "phase4_readiness_report_exists",
        readiness_report.exists(),
        str(readiness_report),
    )
    add_check(
        "phase4_readiness_status_go",
        _contains(readiness_report, "Status: GO"),
        "Status must contain `GO`",
    )
    add_check(
        "phase4_readiness_10_of_10",
        _contains(readiness_report, "Erfüllte Kriterien: 10/10"),
        "Criteria count must be `10/10`",
    )
    add_check(
        "release_readiness_doc_exists",
        release_readiness.exists(),
        str(release_readiness),
    )
    add_check(
        "release_readiness_contains_expected_tag",
        _contains(release_readiness, args.expected_tag),
        f"Must reference expected tag `{args.expected_tag}`",
    )
    add_check(
        "release_notes_exist",
        release_notes.exists(),
        str(release_notes),
    )
    add_check(
        "phase4_go_decision_present",
        _contains(decision_ledger, args.require_decision_id),
        f"Decision ledger must contain `{args.require_decision_id}`",
    )

    all_ok = all(item["ok"] for item in checks)
    status = "PASS" if all_ok else "FAIL"
    report = {
        "generated_at_utc": _utc_now(),
        "status": status,
        "expected_tag": args.expected_tag,
        "checks": checks,
    }

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    _write(out_json, json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    md_lines = [
        "# Phase4 Release Preflight",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Expected tag: `{args.expected_tag}`",
        f"- Status: `{status}`",
        "",
        "## Checks",
    ]
    for item in checks:
        md_lines.append(f"- {item['name']}: {'YES' if item['ok'] else 'NO'} ({item['details']})")
    _write(out_md, "\n".join(md_lines) + "\n")

    print(json.dumps({"status": status, "out_json": str(out_json), "out_md": str(out_md)}))
    return 0 if all_ok else 10


if __name__ == "__main__":
    raise SystemExit(main())
