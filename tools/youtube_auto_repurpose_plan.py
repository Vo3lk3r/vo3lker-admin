from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build(conversion: dict, limit: int) -> dict:
    winners = conversion.get("top_winners", []) or []
    rows = []
    for w in winners[: max(1, limit)]:
        run_id = str(w.get("run_id", ""))
        topic = str(w.get("topic", ""))
        rows.append(
            {
                "run_id": run_id,
                "topic": topic,
                "assets": [
                    "short_1_hook_0_15s",
                    "short_2_problem_15_30s",
                    "short_3_payoff_30_45s",
                    "quote_card_thumbnail_variant",
                ],
            }
        )
    return {
        "source_winners": len(rows),
        "repurpose_plan": rows,
        "actions": ["generate_3_shorts_per_winner", "publish_repurpose_pack_with_same_offer_link"],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = ["# Auto Repurpose Plan", "", f"- source_winners: {payload.get('source_winners', 0)}", "", "## Plan"]
    for row in payload.get("repurpose_plan", []):
        lines.append(f"- {row['run_id']} ({row['topic']})")
        for asset in row.get("assets", []):
            lines.append(f"  - {asset}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create short-form repurpose plan from winning long-form runs.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--json-out", default="output/autopilot/auto_repurpose_plan.json")
    parser.add_argument("--md-out", default="output/autopilot/auto_repurpose_plan.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.conversion), args.limit)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
