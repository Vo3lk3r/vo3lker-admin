#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _gh_api(url: str) -> dict[str, Any]:
    proc = subprocess.run(
        ["gh", "api", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh api failed ({proc.returncode}): {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate flaky-rate report for last N CI runs")
    parser.add_argument("--repo", default="Vo3lk3r/vo3lker-admin")
    parser.add_argument("--workflow", default="ci.yml", help="Workflow file name")
    parser.add_argument("--branch", default="", help="Optional branch filter; empty = all branches")
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--threshold-pct", type=float, default=2.0)
    parser.add_argument("--out-json", default="reports/phase4/flaky_ci_report_2026-02-28.json")
    parser.add_argument("--out-md", default="reports/phase4/flaky_ci_report_2026-02-28.md")
    args = parser.parse_args()

    # Fetch enough runs and then trim to the latest N completed.
    url = f"repos/{args.repo}/actions/workflows/{args.workflow}/runs?status=completed&per_page=100"
    if args.branch:
        url += f"&branch={args.branch}"
    payload = _gh_api(url)
    runs = payload.get("workflow_runs", [])[: args.runs]

    if len(runs) < args.runs:
        raise RuntimeError(f"Not enough completed runs for analysis: {len(runs)} < {args.runs}")

    # Flaky heuristic:
    # A SHA is considered flaky if in the analyzed window it has both success and failure conclusions.
    by_sha: dict[str, set[str]] = defaultdict(set)
    for run in runs:
        sha = run.get("head_sha", "")
        conclusion = (run.get("conclusion") or "").lower()
        if sha and conclusion:
            by_sha[sha].add(conclusion)

    flaky_shas = {
        sha
        for sha, conclusions in by_sha.items()
        if "success" in conclusions and ("failure" in conclusions or "timed_out" in conclusions)
    }

    flaky_runs = [r for r in runs if r.get("head_sha") in flaky_shas]
    flaky_pct = (len(flaky_runs) / len(runs)) * 100.0 if runs else 0.0
    passes_threshold = flaky_pct <= args.threshold_pct

    report = {
        "generated_at_utc": _utc_now(),
        "repo": args.repo,
        "workflow": args.workflow,
        "branch": args.branch,
        "window_size": len(runs),
        "threshold_pct": args.threshold_pct,
        "flaky_definition": "same head_sha has both success and failure/timed_out conclusions within analysis window",
        "flaky_runs": len(flaky_runs),
        "flaky_pct": round(flaky_pct, 3),
        "passes_threshold": passes_threshold,
        "flaky_shas": sorted(flaky_shas),
        "sample_runs": [
            {
                "id": r.get("id"),
                "head_sha": r.get("head_sha"),
                "run_attempt": r.get("run_attempt"),
                "conclusion": r.get("conclusion"),
                "created_at": r.get("created_at"),
                "html_url": r.get("html_url"),
            }
            for r in runs
        ],
    }

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# Phase4 Flaky CI Report",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Repo: `{args.repo}`",
        f"- Workflow: `{args.workflow}`",
        f"- Branch: `{args.branch}`",
        f"- Window: `{report['window_size']}` completed runs",
        f"- Flaky runs: `{report['flaky_runs']}`",
        f"- Flaky rate: `{report['flaky_pct']}%`",
        f"- Threshold: `<= {args.threshold_pct}%`",
        f"- Passes threshold: `{'YES' if passes_threshold else 'NO'}`",
        "",
        "## Flaky Definition",
        "",
        report["flaky_definition"],
    ]
    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps({"flaky_pct": report["flaky_pct"], "passes_threshold": passes_threshold}))
    return 0 if passes_threshold else 10


if __name__ == "__main__":
    raise SystemExit(main())
