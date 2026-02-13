from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the 12 growth-ops analyzers in sequence.")
    parser.add_argument("--python", default=".venv/Scripts/python.exe")
    parser.add_argument("--json-out", default="output/autopilot/growth_ops_12x.json")
    args = parser.parse_args()

    root = _repo_root()
    py = str((root / args.python).resolve())
    scripts = [
        "tools/youtube_revenue_leak_scan.py",
        "tools/youtube_comment_intent_mining.py",
        "tools/youtube_hook_rotation_plan.py",
        "tools/youtube_offer_topic_match.py",
        "tools/youtube_upload_time_optimizer.py",
        "tools/youtube_refund_risk_report.py",
        "tools/youtube_voice_persona_report.py",
        "tools/youtube_thumbnail_legibility_audit.py",
        "tools/youtube_script_compliance_filter.py",
        "tools/youtube_evergreen_fallback_queue.py",
        "tools/youtube_cost_per_winner_report.py",
        "tools/youtube_auto_repurpose_plan.py",
        "tools/youtube_funnel_dropoff_report.py",
        "tools/youtube_bandit_allocator.py",
    ]
    rows = []
    for script in scripts:
        cmd = [py, script]
        cp = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        rows.append({"script": script, "exit_code": cp.returncode, "ok": cp.returncode == 0})
    payload = {
        "total": len(rows),
        "ok": sum(1 for r in rows if r["ok"]),
        "failed": sum(1 for r in rows if not r["ok"]),
        "rows": rows,
    }
    out = root / args.json_out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
