from __future__ import annotations

import argparse
import json
import random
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


def _arms_from_conversion(conversion: dict, hooks: dict) -> list[dict]:
    hook_rows = hooks.get("plan", []) or []
    hook_cycle = [str(h.get("hook_prefix", "Fakt ist:")) for h in hook_rows] or ["Fakt ist:", "Stell dir vor:"]
    arms: list[dict] = []
    winners = conversion.get("top_winners", []) or []
    if not winners:
        return [{"arm_id": "fallback_arm", "style": "tech_authority", "hook_prefix": hook_cycle[0], "thumbnail_variant": 2, "sales": 0, "trials": 1}]
    for idx, row in enumerate(winners):
        style = str(row.get("style", "tech_authority"))
        clicks = max(1, int(row.get("clicks", 0)))
        sales = int(row.get("sales", 0))
        arms.append(
            {
                "arm_id": f"{style}_h{(idx % len(hook_cycle)) + 1}_t{(idx % 3) + 1}",
                "style": style,
                "hook_prefix": hook_cycle[idx % len(hook_cycle)],
                "thumbnail_variant": (idx % 3) + 1,
                "sales": sales,
                "trials": clicks,
            }
        )
    return arms


def _thompson_score(arm: dict, rng: random.Random) -> float:
    alpha = 1 + int(arm.get("sales", 0))
    beta = 1 + max(0, int(arm.get("trials", 1)) - int(arm.get("sales", 0)))
    return rng.betavariate(alpha, beta)


def _build(conversion: dict, hooks: dict, budget: int, seed: int) -> dict:
    rng = random.Random(seed)
    arms = _arms_from_conversion(conversion, hooks)
    scored = []
    for arm in arms:
        s = _thompson_score(arm, rng)
        scored.append({**arm, "bandit_score": round(s, 4)})
    scored.sort(key=lambda x: x["bandit_score"], reverse=True)

    # Allocation with soft exploration
    total_weight = sum(max(0.05, a["bandit_score"]) for a in scored)
    alloc = []
    for arm in scored:
        weight = max(0.05, arm["bandit_score"])
        share = weight / max(0.0001, total_weight)
        slots = max(1, round(share * budget))
        alloc.append({**arm, "allocation_share": round(share, 3), "allocated_slots": int(slots)})
    alloc.sort(key=lambda x: x["allocated_slots"], reverse=True)

    actions = [
        "run_next_batch_with_allocated_slots",
        "append_sales_feedback_and_rerun_bandit_allocator_daily",
    ]
    return {"budget_slots": budget, "arms": alloc, "actions": actions}


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Bandit Allocator",
        "",
        f"- budget_slots: {payload.get('budget_slots', 0)}",
        "",
        "## Allocations",
    ]
    for arm in payload.get("arms", []):
        lines.append(
            f"- {arm['arm_id']}: slots={arm['allocated_slots']} share={arm['allocation_share']} style={arm['style']} hook=\"{arm['hook_prefix']}\" thumb=v{arm['thumbnail_variant']}"
        )
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Allocate next batch via Thompson-sampling bandit over style+hook+thumbnail arms.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--hooks", default="output/autopilot/hook_rotation_plan.json")
    parser.add_argument("--budget-slots", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json-out", default="output/autopilot/bandit_allocator.json")
    parser.add_argument("--md-out", default="output/autopilot/bandit_allocator.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.conversion), _load(root / args.hooks), args.budget_slots, args.seed)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

