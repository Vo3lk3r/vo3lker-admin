from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

CHECKLIST_TEXT = """# Final Cut Checklist

- [ ] Hook in first 3 seconds is clear and strong
- [ ] Voice sounds natural and intelligible
- [ ] Captions are readable on mobile
- [ ] Thumbnail headline and contrast are clear
- [ ] CTA in description + pinned comment is consistent
- [ ] No risky claims / policy violations
- [ ] Overall pacing feels professional
"""


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _collect_run_dirs(dist_root: Path, window: int) -> list[Path]:
    dirs = [p for p in dist_root.iterdir() if p.is_dir() and not p.name.startswith("_")] if dist_root.exists() else []
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return dirs[: max(1, window)]


def _seed_final_cut_files(run_dir: Path) -> None:
    checklist = run_dir / "FINAL_CUT_CHECKLIST.md"
    approval = run_dir / "FINAL_CUT_APPROVAL.json"
    if not checklist.exists():
        checklist.write_text(CHECKLIST_TEXT, encoding="utf-8")
    if not approval.exists():
        payload = {
            "approved": False,
            "reviewer": "",
            "reviewed_at": "",
            "notes": "Pending human final cut review",
        }
        approval.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _read_approval(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "ja"}
    if isinstance(value, (int, float)):
        return value != 0
    return False


def _build(run_dirs: list[Path], min_rate: float) -> dict:
    details: list[dict] = []
    approved = 0
    for run_dir in run_dirs:
        approval = _read_approval(run_dir / "FINAL_CUT_APPROVAL.json")
        reviewer = str(approval.get("reviewer", "")).strip()
        is_approved = _to_bool(approval.get("approved", False)) and bool(reviewer)
        approved += 1 if is_approved else 0
        details.append(
            {
                "run_id": run_dir.name,
                "approved": is_approved,
                "reviewer": reviewer,
                "has_checklist": (run_dir / "FINAL_CUT_CHECKLIST.md").exists(),
            }
        )
    total = len(details)
    rate = round((approved / max(1, total)), 3)
    readiness = round(rate * 100.0, 1)
    decision = "pass" if rate >= float(min_rate) else "block"
    actions = ["require_human_final_cut_before_publish", "assign_reviewer_and_sign_off_latest_runs"]
    if decision == "block":
        actions.insert(0, "hold_scale_until_final_cut_approved")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runs_checked": total,
        "approved_runs": approved,
        "approval_rate": rate,
        "final_cut_readiness": readiness,
        "decision": decision,
        "actions": actions,
        "details": details,
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# YouTube Final Cut Gate",
        "",
        f"- runs_checked: {payload.get('runs_checked', 0)}",
        f"- approved_runs: {payload.get('approved_runs', 0)}",
        f"- approval_rate: {payload.get('approval_rate', 0)}",
        f"- final_cut_readiness: {payload.get('final_cut_readiness', 0)}",
        f"- decision: {payload.get('decision', 'unknown')}",
        "",
        "## Actions",
    ]
    for a in payload.get("actions", []):
        lines.append(f"- {a}")
    lines.extend(["", "## Details"])
    for d in payload.get("details", []):
        lines.append(
            f"- {d['run_id']}: approved={d['approved']} reviewer={d['reviewer']} checklist={d['has_checklist']}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Human final cut approval gate.")
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--min-rate", type=float, default=1.0)
    parser.add_argument("--seed-latest", action="store_true", default=True)
    parser.add_argument(
        "--fail-on-block",
        action="store_true",
        default=True,
        help="Return exit code 1 when decision=block.",
    )
    parser.add_argument("--json-out", default="output/autopilot/final_cut_gate.json")
    parser.add_argument("--md-out", default="output/autopilot/final_cut_gate.md")
    args = parser.parse_args()

    root = _repo_root()
    run_dirs = _collect_run_dirs(root / "dist", args.window)
    if args.seed_latest and run_dirs:
        _seed_final_cut_files(run_dirs[0])
    payload = _build(run_dirs, args.min_rate)
    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    if args.fail_on_block and str(payload.get("decision", "")).strip().lower() == "block":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
