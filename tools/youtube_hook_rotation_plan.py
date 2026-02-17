from __future__ import annotations

import argparse
import json
from pathlib import Path

HOOKS = [
    "Fakt ist:",
    "Stell dir vor:",
    "Eine Frage, die alles veraendert:",
    "Unglaublich, aber wahr:",
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build(cohort: dict, limit: int) -> dict:
    best_style = str(cohort.get("best_style", "tech_authority"))
    rows = []
    for idx in range(max(1, limit)):
        hook = HOOKS[idx % len(HOOKS)]
        rows.append({"slot": idx + 1, "style": best_style, "hook_prefix": hook, "goal": "improve_first_3s_retention"})
    return {
        "best_style": best_style,
        "rotation_slots": len(rows),
        "plan": rows,
        "actions": ["apply_rotation_to_next_batch", "track_hook_score_in_qa_report"],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Hook Rotation Plan",
        "",
        f"- best_style: {payload.get('best_style', 'unknown')}",
        f"- rotation_slots: {payload.get('rotation_slots', 0)}",
        "",
        "## Plan",
    ]
    for row in payload.get("plan", []):
        lines.append(f"- slot {row['slot']}: {row['hook_prefix']} ({row['style']})")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create hook rotation plan for next batch.")
    parser.add_argument("--cohort", default="output/autopilot/cohort_report.json")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--json-out", default="output/autopilot/hook_rotation_plan.json")
    parser.add_argument("--md-out", default="output/autopilot/hook_rotation_plan.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.cohort), args.limit)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
