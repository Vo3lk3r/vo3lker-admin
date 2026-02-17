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


def _arm_key(style: str, hook_prefix: str, thumbnail_variant: int) -> str:
    return f"{style.strip().lower()}|{hook_prefix.strip().lower()}|v{int(thumbnail_variant)}"


def _collect_override_history(dist_root: Path, window: int) -> dict[str, dict[str, float]]:
    paths = list(dist_root.glob("*/run_manifest.json"))
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    stats: dict[str, dict[str, float]] = {}
    for path in paths[: max(1, window)]:
        try:
            m = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        inputs = m.get("inputs", {})
        style = str(inputs.get("style", "")).strip()
        hook = str(inputs.get("hook_prefix_override", "")).strip()
        thumb = int(inputs.get("thumbnail_variant_prefer", 0) or 0)
        if not style or not hook or thumb not in {1, 2, 3}:
            continue
        key = _arm_key(style, hook, thumb)
        o = m.get("checks", {}).get("qa_metrics", {}).get("override_consistency", {})
        ok = bool(o.get("override_consistency_ok", False))
        if key not in stats:
            stats[key] = {"seen": 0.0, "fails": 0.0}
        stats[key]["seen"] += 1
        if not ok:
            stats[key]["fails"] += 1
    for _, row in stats.items():
        seen = max(1.0, float(row.get("seen", 0.0)))
        row["fail_rate"] = round(float(row.get("fails", 0.0)) / seen, 3)
    return stats


def _arms_from_conversion(conversion: dict, hooks: dict) -> list[dict]:
    hook_rows = hooks.get("plan", []) or []
    hook_cycle = [str(h.get("hook_prefix", "Fakt ist:")) for h in hook_rows] or ["Fakt ist:", "Stell dir vor:"]
    arms: list[dict] = []
    winners = conversion.get("top_winners", []) or []
    if not winners:
        return [
            {
                "arm_id": "fallback_arm",
                "style": "tech_authority",
                "hook_prefix": hook_cycle[0],
                "thumbnail_variant": 2,
                "sales": 0,
                "trials": 1,
            }
        ]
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


def _build(
    conversion: dict,
    hooks: dict,
    budget: int,
    seed: int,
    override_history: dict[str, dict[str, float]] | None = None,
    min_history_for_block: int = 2,
    block_fail_rate: float = 0.5,
) -> dict:
    rng = random.Random(seed)
    history = override_history or {}
    arms = _arms_from_conversion(conversion, hooks)
    scored = []
    for arm in arms:
        raw = _thompson_score(arm, rng)
        key = _arm_key(str(arm.get("style", "")), str(arm.get("hook_prefix", "")), int(arm.get("thumbnail_variant", 0)))
        h = history.get(key, {"seen": 0.0, "fails": 0.0, "fail_rate": 0.0})
        seen = int(h.get("seen", 0.0))
        fail_rate = float(h.get("fail_rate", 0.0))
        blocked = seen >= int(min_history_for_block) and fail_rate >= float(block_fail_rate)
        penalty = max(0.1, 1.0 - fail_rate)
        adjusted = 0.0 if blocked else raw * penalty
        scored.append(
            {
                **arm,
                "override_history_seen": seen,
                "override_fail_rate": round(fail_rate, 3),
                "override_penalty": round(penalty, 3),
                "blocked": blocked,
                "raw_bandit_score": round(raw, 4),
                "bandit_score": round(adjusted, 4),
            }
        )
    scored.sort(key=lambda x: x["bandit_score"], reverse=True)

    # Allocation with soft exploration
    active = [a for a in scored if not bool(a.get("blocked", False))]
    total_weight = sum(max(0.05, float(a["bandit_score"])) for a in active)
    alloc = []
    for arm in scored:
        if bool(arm.get("blocked", False)):
            alloc.append({**arm, "allocation_share": 0.0, "allocated_slots": 0})
            continue
        weight = max(0.05, float(arm["bandit_score"]))
        share = weight / max(0.0001, total_weight)
        slots = max(1, round(share * budget))
        alloc.append({**arm, "allocation_share": round(share, 3), "allocated_slots": int(slots)})
    alloc.sort(key=lambda x: x["allocated_slots"], reverse=True)

    actions = [
        "run_next_batch_with_allocated_slots",
        "append_sales_feedback_and_rerun_bandit_allocator_daily",
    ]
    blocked_ids = [
        str(a.get("arm_id", ""))
        for a in alloc
        if int(a.get("allocated_slots", 0)) <= 0 and bool(a.get("blocked", False))
    ]
    if blocked_ids:
        actions.append("blocked_arms_detected_review_override_consistency_failures")
    return {
        "budget_slots": budget,
        "arms": alloc,
        "blocked_arm_ids": blocked_ids,
        "override_guard": {
            "min_history_for_block": int(min_history_for_block),
            "block_fail_rate": float(block_fail_rate),
        },
        "actions": actions,
    }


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
            f"- {arm['arm_id']}: slots={arm['allocated_slots']} share={arm['allocation_share']} style={arm['style']} hook=\"{arm['hook_prefix']}\" thumb=v{arm['thumbnail_variant']} blocked={arm.get('blocked', False)} fail_rate={arm.get('override_fail_rate', 0)}"
        )
    lines.extend(["", f"- blocked_arm_ids: {', '.join(payload.get('blocked_arm_ids', []))}"])
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Allocate next batch via Thompson-sampling bandit over style+hook+thumbnail arms."
    )
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--hooks", default="output/autopilot/hook_rotation_plan.json")
    parser.add_argument("--budget-slots", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--history-window", type=int, default=150)
    parser.add_argument("--min-history-for-block", type=int, default=2)
    parser.add_argument("--block-fail-rate", type=float, default=0.5)
    parser.add_argument("--json-out", default="output/autopilot/bandit_allocator.json")
    parser.add_argument("--md-out", default="output/autopilot/bandit_allocator.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(
        _load(root / args.conversion),
        _load(root / args.hooks),
        args.budget_slots,
        args.seed,
        override_history=_collect_override_history(root / "dist", args.history_window),
        min_history_for_block=args.min_history_for_block,
        block_fail_rate=args.block_fail_rate,
    )
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
