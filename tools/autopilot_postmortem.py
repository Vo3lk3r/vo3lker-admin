from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _failed_steps(summary: dict) -> list[dict]:
    return [s for s in summary.get("steps", []) if s.get("status") != "ok"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate postmortem for failed autopilot runs.")
    parser.add_argument("--summary", default="output/autopilot/master/latest.json")
    parser.add_argument("--json-out", default="output/autopilot/postmortem_latest.json")
    parser.add_argument("--md-out", default="output/autopilot/postmortem_latest.md")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    summary = _load(root / args.summary)
    if not summary:
        print(json.dumps({"status": "skip", "reason": "missing_summary"}, ensure_ascii=False))
        return 0

    status = str(summary.get("status", "unknown"))
    failed = _failed_steps(summary)
    should_write = status != "ok"

    payload = {
        "status": "generated" if should_write else "skip",
        "run_id": summary.get("run_id", "n/a"),
        "mode": summary.get("mode", "unknown"),
        "run_status": status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "failed_steps": [
            {
                "name": s.get("name", "unknown"),
                "classification": s.get("classification", "unknown"),
                "exit_code": s.get("exit_code", 0),
            }
            for s in failed
        ],
        "recommendation": summary.get("recommendation", "run_recovery_mode"),
        "actions": [
            "run_mode:recovery",
            "inspect_failed_steps",
            "re-run_data_contract_guard",
            "re-run_publish_and_final_cut_gates",
        ] if should_write else [],
    }

    if should_write:
        (root / args.json_out).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        md_lines = [
            "# Autopilot Postmortem",
            f"- run_id: {payload['run_id']}",
            f"- mode: {payload['mode']}",
            f"- run_status: {payload['run_status']}",
            f"- generated_at: {payload['generated_at']}",
            "",
            "## Failed Steps",
        ]
        for item in payload["failed_steps"]:
            md_lines.append(
                f"- {item['name']} | class={item['classification']} | exit={item['exit_code']}"
            )
        md_lines += ["", "## Actions"]
        for action in payload["actions"]:
            md_lines.append(f"- {action}")
        (root / args.md_out).write_text("\n".join(md_lines), encoding="utf-8")

    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
