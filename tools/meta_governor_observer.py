"""
Meta Governor - Stage 1 (Observer)

Sensing + Reasoning + Reporting with strict guardrails.
- Reads evaluation summary and optional trend dataset
- Detects regressions/spikes/drift
- Produces compact governor summary and JSONL audit
- Dry-run by default (no write actions). If ISSUES_WRITE=true, can post an
  update comment to the nightly trend issue.

Inputs:
- Evaluation summary: prefers output/evaluation_summary.json, else eval/results/evaluation_summary.json
- Trend dataset: docs/metrics-dashboard/data/trend.json (optional)

Env:
- DRY_RUN: "1" (default) or "0" to allow actions
- ISSUES_WRITE: "0" (default) or "1" to allow issue updates
- TREND_ISSUE_NUMBER: optional explicit issue number
- GITHUB_TOKEN: required for issue updates; otherwise script stays in report-only
- GITHUB_REPOSITORY: owner/repo (provided by GitHub Actions)

Outputs (local artifacts):
- out/governor/governor_summary.json
- out/governor/governor_audit.jsonl

Actions (allowlist, only if DRY_RUN=0 and ISSUES_WRITE=1):
- Post a comment on trend issue with summarized KPIs and ALERT/SPIKE markers

This script is stdlib-only and safe by design.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "out" / "governor"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_PATH = OUT_DIR / "governor_summary.json"
AUDIT_PATH = OUT_DIR / "governor_audit.jsonl"


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _find_eval_summary() -> Path | None:
    candidates = [
        REPO_ROOT / "output" / "evaluation_summary.json",
        REPO_ROOT / "eval" / "results" / "evaluation_summary.json",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _load_trend() -> list[dict[str, Any]]:
    p = REPO_ROOT / "docs" / "metrics-dashboard" / "data" / "trend.json"
    payload = _read_json(p) or []
    if isinstance(payload, list):
        return payload
    return []


@dataclass
class KPIs:
    overall_pass_rate: float
    fail_count: int
    mode: str
    dataset_type: str
    drop_pp: float
    fail_spike: bool
    alert: bool
    top_reason: str


def _extract_current_kpis(eval_summary: dict[str, Any]) -> dict[str, Any]:
    overall = float(eval_summary.get("overall_pass_rate_percent") or 0.0)
    metrics = eval_summary.get("metrics") or {}
    # infer fail_count: sum of fails across evaluators if present
    fail_count = 0
    top_reason = ""
    max_fail = -1
    for name, m in metrics.items():
        fails = int((m or {}).get("fail") or 0)
        fail_count += fails
        if fails > max_fail:
            max_fail = fails
            top_reason = name
    return {"overall": overall, "fail_count": fail_count, "top_reason": top_reason or "unknown"}


def _compute_regression_kpis(eval_summary: dict[str, Any], trend: list[dict[str, Any]]) -> KPIs:
    cur = _extract_current_kpis(eval_summary)
    mode = str((eval_summary.get("mode") or "").strip() or "unknown")
    dataset_type = str((eval_summary.get("dataset_type") or "").strip() or "unknown")

    # drop_pp vs latest trend point
    drop_pp = 0.0
    fail_spike = False
    alert = False
    if trend:
        # assume sorted ascending by date in trend.json
        last = trend[-1]
        last_pass = float(last.get("overall_pass_rate") or 0.0) * 100.0
        drop_pp = max(0.0, last_pass - cur["overall"])  # positive means drop compared to last point
        last_fail = int(last.get("fail_count") or 0)
        # spike if fail increased by >=20% or by >=5 absolute
        if cur["fail_count"] >= max(last_fail + 5, int(round(last_fail * 1.2))):
            fail_spike = True
        alert = bool(last.get("alert") or False)

    return KPIs(
        overall_pass_rate=cur["overall"],
        fail_count=cur["fail_count"],
        mode=mode,
        dataset_type=dataset_type,
        drop_pp=round(drop_pp, 2),
        fail_spike=fail_spike,
        alert=alert,
        top_reason=str(cur["top_reason"]),
    )


def _write_audit(event: dict[str, Any]) -> None:
    line = json.dumps({"ts": datetime.now().isoformat(), **event}, ensure_ascii=False)
    with AUDIT_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _post_issue_comment(owner: str, repo: str, issue_number: int, token: str, body: str) -> tuple[int, str]:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"
    req = Request(url, data=json.dumps({"body": body}).encode("utf-8"))
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    with urlopen(req) as resp:
        status = resp.getcode()
        payload = resp.read().decode("utf-8")
    return status, payload


def _find_trend_issue(owner: str, repo: str, token: str) -> int | None:
    num_env = os.environ.get("TREND_ISSUE_NUMBER")
    if num_env and str(num_env).strip().isdigit():
        return int(num_env)
    # Fallback: search open issues with label nightly-trend
    url = f"https://api.github.com/repos/{owner}/{repo}/issues?state=open&labels=nightly-trend&per_page=1"
    req = Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    try:
        with urlopen(req) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    if isinstance(payload, list) and payload:
        n = payload[0].get("number")
        if isinstance(n, int):
            return n
    return None


# ----------------------------------------------------------------------------
# Stage 2 helpers: regression ticket automation (allowlist, guarded)
# ----------------------------------------------------------------------------


def _make_dedup_key(kpis: KPIs) -> str:
    return f"{kpis.dataset_type.lower()}|{kpis.mode.lower()}|{kpis.top_reason.lower()}"


def _list_regression_issues(owner: str, repo: str, token: str, label: str = "regression") -> list[dict]:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues?state=open&labels={label}&per_page=50"
    req = Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    try:
        with urlopen(req) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []
    return payload if isinstance(payload, list) else []


def _create_regression_issue(
    owner: str, repo: str, token: str, title: str, body: str, labels: list[str]
) -> tuple[int, str]:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"
    req = Request(url, data=json.dumps({"title": title, "body": body, "labels": labels}).encode("utf-8"))
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    with urlopen(req) as resp:
        status = resp.getcode()
        payload = resp.read().decode("utf-8")
    return status, payload


def _comment_issue(owner: str, repo: str, token: str, issue_number: int, body: str) -> tuple[int, str]:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"
    req = Request(url, data=json.dumps({"body": body}).encode("utf-8"))
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    with urlopen(req) as resp:
        status = resp.getcode()
        payload = resp.read().decode("utf-8")
    return status, payload


def _plan_and_maybe_ticket(
    summary: dict[str, Any], kpis: KPIs, owner: str, repo: str, token: str, dry_run: bool, issues_write: bool
) -> None:
    """Stage 2 ticket-automation with guardrails and dedup.

    Trigger only when drop_pp > 5 or fail_spike == True.
    Dedup key: <dataset_type>|<semantic_mode>|<top_reason>.
    Actions: create new regression issue or comment existing one.
    """
    trigger = (kpis.drop_pp > 5.0) or kpis.fail_spike
    label = os.environ.get("GOVERNOR_REGRESSION_LABEL", "regression")
    dedup_key = _make_dedup_key(kpis)
    _write_audit({"event": "regression_plan", "trigger": trigger, "dedup_key": dedup_key})

    if not trigger:
        return

    title = f"Regression: {kpis.top_reason} ({kpis.dataset_type}/{kpis.mode})"
    body_lines = [
        f"Dedup-Key: `{dedup_key}`",
        f"drop_pp: {kpis.drop_pp:.2f}",
        f"fail_spike: {kpis.fail_spike}",
        f"overall_pass_rate: {kpis.overall_pass_rate:.2f}%",
        f"fail_count: {kpis.fail_count}",
        f"dataset: {kpis.dataset_type} | mode: {kpis.mode}",
        "\nSuggested actions:",
        "- Investigate recent failing evaluator(s)",
        "- Review dataset changes / semantic backend mode",
        "- Consider temporary gate adjustments (human approval)",
    ]
    body = "\n".join(body_lines)

    if dry_run or not issues_write or not token or not owner or not repo:
        _write_audit({"event": "regression_skip_write", "reason": "dry_or_missing_perms"})
        return

    # Dedup: find existing regression issues with same key
    existing = _list_regression_issues(owner, repo, token, label=label)
    target_issue: dict[str, Any] | None = None
    for it in existing:
        t = str(it.get("title") or "")
        b = str(it.get("body") or "")
        if (dedup_key in t) or (dedup_key in b):
            target_issue = it
            break

    try:
        if target_issue and isinstance(target_issue.get("number"), int):
            num = int(target_issue["number"])
            status, payload = _comment_issue(owner, repo, token, num, body)
            _write_audit({"event": "regression_issue_commented", "issue": num, "status": status})
            print(f"[Governor] Regression comment added to #{num} (status {status}).")
        else:
            # Create new regression issue including dedup key in title for easier matching
            title_with_key = f"{title} [{dedup_key}]"
            status, payload = _create_regression_issue(owner, repo, token, title_with_key, body, labels=[label])
            _write_audit({"event": "regression_issue_created", "status": status})
            print(f"[Governor] Regression issue created (status {status}).")
    except Exception as e:
        _write_audit({"event": "regression_issue_error", "error": type(e).__name__})
        print("[Governor] Regression ticket action failed; recorded in audit.")


def main() -> int:
    eval_path = _find_eval_summary()
    if not eval_path:
        _write_audit({"event": "missing_eval_summary"})
        SUMMARY_PATH.write_text(json.dumps({"status": "no-data"}, indent=2), encoding="utf-8")
        print("[Governor] No evaluation_summary.json found; wrote empty summary.")
        return 0

    eval_summary = _read_json(eval_path) or {}
    trend = _load_trend()
    kpis = _compute_regression_kpis(eval_summary, trend)

    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "inputs": {
            "eval_summary_path": str(eval_path.relative_to(REPO_ROOT)),
            "trend_points": len(trend),
        },
        "kpis": {
            "overall_pass_rate_percent": kpis.overall_pass_rate,
            "fail_count": kpis.fail_count,
            "drop_pp": kpis.drop_pp,
            "fail_spike": kpis.fail_spike,
            "mode": kpis.mode,
            "dataset_type": kpis.dataset_type,
            "top_reason": kpis.top_reason,
            "alert_prev": kpis.alert,
        },
        "decision": {
            "alert": bool(kpis.alert or (kpis.drop_pp > 5.0) or kpis.fail_spike),
            "reason": (
                "drop>5pp"
                if kpis.drop_pp > 5.0
                else ("fail_spike" if kpis.fail_spike else ("prev_alert" if kpis.alert else "stable"))
            ),
        },
    }

    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _write_audit({"event": "summary_written", "path": str(SUMMARY_PATH.relative_to(REPO_ROOT))})

    # Guardrails: dry-run by default; only issues.write when explicitly enabled
    dry_run = os.environ.get("DRY_RUN", "1") != "0"
    issues_write = os.environ.get("ISSUES_WRITE", "0") == "1"
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo_env = os.environ.get("GITHUB_REPOSITORY") or ""
    owner, repo = (repo_env.split("/") + ["", ""])[:2]

    planned_body = (
        "\n".join(
            [
                "### Governor Summary",
                f"- overall_pass_rate: {kpis.overall_pass_rate:.2f}%",
                f"- fail_count: {kpis.fail_count}",
                f"- drop_pp_vs_last: {kpis.drop_pp:.2f}",
                f"- fail_spike: {kpis.fail_spike}",
                f"- mode: {kpis.mode} | dataset: {kpis.dataset_type}",
                f"- top_reason: {kpis.top_reason}",
                f"- decision: {'ALERT' if summary['decision']['alert'] else 'stable'}",
            ]
        )
        + "\n"
    )

    _write_audit({"event": "planned_issue_comment", "dry_run": dry_run, "issues_write": issues_write})

    if dry_run or not issues_write or not token or not owner or not repo:
        print("[Governor] Dry-run or missing permissions; no issue updates performed.")
        # Stage 2 (Ticket-Automation) planning audit (dry-run)
        _plan_and_maybe_ticket(summary, kpis, owner, repo, token, dry_run, issues_write)
        return 0

    trend_issue = _find_trend_issue(owner, repo, token)
    if not trend_issue:
        _write_audit({"event": "trend_issue_not_found"})
        print("[Governor] Trend issue not found; skipping update.")
        # Still evaluate Stage 2 ticketing even if trend issue missing
        _plan_and_maybe_ticket(summary, kpis, owner, repo, token, False, True)
        return 0

    try:
        status, payload = _post_issue_comment(owner, repo, trend_issue, token, planned_body)
        _write_audit({"event": "issue_commented", "status": status, "issue": trend_issue})
        print(f"[Governor] Comment posted to issue #{trend_issue} (status {status}).")
    except Exception as e:
        _write_audit({"event": "issue_comment_failed", "error": type(e).__name__})
        print("[Governor] Failed to post comment; recorded in audit.")

    # Stage 2: Ticket-Automation (controlled)
    _plan_and_maybe_ticket(summary, kpis, owner, repo, token, False, True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
