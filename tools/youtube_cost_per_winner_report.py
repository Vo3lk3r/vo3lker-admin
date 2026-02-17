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


def _collect_manifest_map(dist_root: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in dist_root.glob("*/run_manifest.json"):
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        run_id = str(m.get("run_id", ""))
        if run_id:
            out[run_id] = m
    return out


def _build(conversion: dict, manifests: dict[str, dict], hour_cost: float) -> dict:
    rows = []
    total_cost = 0.0
    total_revenue = 0.0
    for winner in conversion.get("top_winners", []) or []:
        run_id = str(winner.get("run_id", ""))
        revenue = float(winner.get("revenue", 0.0))
        m = manifests.get(run_id, {})
        sec = float(m.get("timings_sec", {}).get("total", 0.0))
        cost = (sec / 3600.0) * hour_cost
        total_cost += cost
        total_revenue += revenue
        rows.append(
            {
                "run_id": run_id,
                "revenue": round(revenue, 2),
                "runtime_sec": round(sec, 2),
                "estimated_cost": round(cost, 2),
                "roi_ratio": round(revenue / max(0.01, cost), 2),
            }
        )
    aggregate = {
        "winner_count": len(rows),
        "cost_total": round(total_cost, 2),
        "revenue_total": round(total_revenue, 2),
        "roi_ratio_total": round(total_revenue / max(0.01, total_cost), 2),
    }
    actions = ["prioritize_high_roi_styles", "reduce_runtime_for_low_roi_winners"]
    return {"aggregate": aggregate, "rows": rows, "actions": actions}


def _write_md(path: Path, payload: dict) -> None:
    agg = payload.get("aggregate", {})
    lines = [
        "# Cost Per Winner Report",
        "",
        f"- winner_count: {agg.get('winner_count', 0)}",
        f"- cost_total: {agg.get('cost_total', 0)}",
        f"- revenue_total: {agg.get('revenue_total', 0)}",
        f"- roi_ratio_total: {agg.get('roi_ratio_total', 0)}",
        "",
        "## Winners",
    ]
    for row in payload.get("rows", []):
        lines.append(f"- {row['run_id']}: revenue={row['revenue']} cost={row['estimated_cost']} roi={row['roi_ratio']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Estimate cost-per-winner and ROI from runtime and revenue.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--hour-cost", type=float, default=2.0)
    parser.add_argument("--json-out", default="output/autopilot/cost_per_winner_report.json")
    parser.add_argument("--md-out", default="output/autopilot/cost_per_winner_report.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.conversion), _collect_manifest_map(root / "dist"), args.hour_cost)
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
