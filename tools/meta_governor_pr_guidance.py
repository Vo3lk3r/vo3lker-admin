"""
Meta Governor - Stage 3 (PR Guidance)

Non-destructive policy guidance: posts Merge-Readiness comments on PRs with KPI context.
No auto-merge, no branch-protection changes. Human approval required.

Inputs:
- GitHub PR context: PR number, base branch, etc. (from ${{ github.event.pull_request }})
- Evaluation summary: output/evaluation_summary.json (if available)
- Trend dataset: docs/metrics-dashboard/data/trend.json (optional)

Env:
- DRY_RUN: "1" (default) or "0" to allow comment posts
- PR_GUIDANCE_WRITE: "0" (default) or "1" to allow PR comments
- GITHUB_TOKEN: required for PR comments
- GITHUB_REPOSITORY: owner/repo (provided by GitHub Actions)

Outputs:
- out/governor/pr_guidance_summary.json (single guidance per run)
- out/governor/pr_guidance_audit.jsonl (decisions logged)

Actions (allowlist, only if DRY_RUN=0 and PR_GUIDANCE_WRITE=1):
- Post a "Merge-Readiness" comment on PR with KPI analysis and recommendations
- Optionally suggest opening a governance PR (human-curated, no auto-merge)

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

SUMMARY_PATH = OUT_DIR / "pr_guidance_summary.json"
AUDIT_PATH = OUT_DIR / "pr_guidance_audit.jsonl"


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


def _write_audit(event: dict[str, Any]) -> None:
    line = json.dumps({"ts": datetime.now().isoformat(), **event}, ensure_ascii=False)
    with AUDIT_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


@dataclass
class PRContext:
    pr_number: int
    pr_title: str
    base_branch: str
    head_branch: str


def _extract_pr_context() -> PRContext | None:
    """Extract PR context from GitHub Actions environment."""
    pr_payload = os.environ.get("GITHUB_PR_JSON") or ""
    if not pr_payload:
        return None
    try:
        payload = json.loads(pr_payload)
        return PRContext(
            pr_number=int(payload.get("number") or 0),
            pr_title=str(payload.get("title") or ""),
            base_branch=str((payload.get("base") or {}).get("ref") or ""),
            head_branch=str((payload.get("head") or {}).get("ref") or ""),
        )
    except Exception:
        return None


def _build_guidance_comment(eval_summary: dict[str, Any], trend: list[dict[str, Any]], pr_ctx: PRContext) -> str:
    """Build a Merge-Readiness guidance comment (non-binding recommendations)."""
    overall = float((eval_summary or {}).get("overall_pass_rate_percent") or 0.0)
    fail_count = 0
    metrics = (eval_summary or {}).get("metrics") or {}
    for _name, m in metrics.items():
        fail_count += int((m or {}).get("fail") or 0)

    lines = [
        f"## 🔍 Merge-Readiness Guidance (PR #{pr_ctx.pr_number})",
        "",
        "**Current KPIs:**",
        f"- overall_pass_rate: {overall:.2f}%",
        f"- fail_count: {fail_count}",
        "",
    ]

    # Compare against latest trend point
    if trend:
        last = trend[-1]
        last_pass = float(last.get("overall_pass_rate") or 0.0) * 100.0
        last_fail = int(last.get("fail_count") or 0)
        drop = max(0.0, last_pass - overall)
        spike = fail_count >= max(last_fail + 5, int(round(last_fail * 1.2)))

        lines.extend(
            [
                "**Trend Comparison (vs latest):**",
                f"- drop_pp: {drop:.2f}pp {'⚠️ ATTENTION' if drop > 5 else '✓'}",
                f"- fail_spike: {'❌ YES' if spike else '✓ NO'}",
                "",
            ]
        )

    lines.extend(
        [
            "**Recommendations:**",
            f"- Review recent changes in [{pr_ctx.head_branch}]({pr_ctx.head_branch})",
            "- Consider running extended evaluation suite before merge",
            "- If gating threshold needs adjustment, discuss in governance PR (no auto-merge)",
            "",
            "**Next Steps:**",
            "- ✓ Approve if metrics are acceptable for your use case",
            "- 📋 Comment on this PR with any concerns or gate adjustments needed",
            "- 🤝 Coordinate with maintainers on governance changes (dedicated PR in `governance/` area)",
            "",
            "*Generated by Meta Governor Stage 3 (PR Guidance). See [docs/governor/README.md](../../docs/governor/README.md) for details.*",
        ]
    )

    return "\n".join(lines)


def _post_pr_comment(owner: str, repo: str, pr_number: int, token: str, body: str) -> tuple[int, str]:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments"
    req = Request(url, data=json.dumps({"body": body}).encode("utf-8"))
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    with urlopen(req) as resp:
        status = resp.getcode()
        payload = resp.read().decode("utf-8")
    return status, payload


def main() -> int:
    pr_ctx = _extract_pr_context()
    if not pr_ctx:
        _write_audit({"event": "no_pr_context"})
        SUMMARY_PATH.write_text(json.dumps({"status": "no-pr"}), encoding="utf-8")
        print("[Governor Stage 3] No PR context; skipping guidance.")
        return 0

    eval_path = _find_eval_summary()
    eval_summary = _read_json(eval_path) or {}
    trend = _load_trend()

    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "pr": {
            "number": pr_ctx.pr_number,
            "title": pr_ctx.pr_title,
            "base": pr_ctx.base_branch,
            "head": pr_ctx.head_branch,
        },
        "inputs": {
            "eval_summary_path": str(eval_path.relative_to(REPO_ROOT)) if eval_path else None,
            "trend_points": len(trend),
        },
    }

    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _write_audit({"event": "summary_written", "pr": pr_ctx.pr_number})

    dry_run = os.environ.get("DRY_RUN", "1") != "0"
    pr_guidance_write = os.environ.get("PR_GUIDANCE_WRITE", "0") == "1"
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo_env = os.environ.get("GITHUB_REPOSITORY") or ""
    owner, repo = (repo_env.split("/") + ["", ""])[:2]

    guidance_body = _build_guidance_comment(eval_summary, trend, pr_ctx)
    _write_audit({"event": "guidance_planned", "pr": pr_ctx.pr_number, "dry_run": dry_run})

    if dry_run or not pr_guidance_write or not token or not owner or not repo:
        print("[Governor Stage 3] Dry-run or missing permissions; no PR comment posted.")
        print(f"[Governor Stage 3] Planned comment length: {len(guidance_body)} chars")
        return 0

    try:
        status, payload = _post_pr_comment(owner, repo, pr_ctx.pr_number, token, guidance_body)
        _write_audit({"event": "pr_comment_posted", "pr": pr_ctx.pr_number, "status": status})
        print(f"[Governor Stage 3] Comment posted to PR #{pr_ctx.pr_number} (status {status}).")
    except Exception as e:
        _write_audit({"event": "pr_comment_failed", "pr": pr_ctx.pr_number, "error": type(e).__name__})
        print("[Governor Stage 3] Failed to post comment; recorded in audit.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
