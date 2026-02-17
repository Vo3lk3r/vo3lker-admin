from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Pick best runs by revenue/profit score from conversion report.")
    parser.add_argument("--report", default="output/autopilot/conversion_report.json")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument(
        "--tier-filter",
        default="live",
        choices=["all", "live", "imported", "synthetic"],
        help="Prefer winners from selected data tier (default: live).",
    )
    parser.add_argument("--min-sales", type=int, default=1, help="Minimum sales required across picked winners.")
    parser.add_argument("--min-profit-score", type=float, default=20.0, help="Minimum profit score for each winner.")
    parser.add_argument("--json-out", default="output/autopilot/revenue_winner_pick.json")
    parser.add_argument("--md-out", default="output/autopilot/revenue_winner_pick.md")
    args = parser.parse_args()

    root = _repo_root()
    report_path = root / args.report
    payload = {}
    if report_path.exists():
        try:
            payload = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception:
            payload = {}

    winners = payload.get("top_winners", []) if isinstance(payload, dict) else []
    if args.tier_filter != "all":
        winners = [w for w in winners if str(w.get("data_quality_tier", "")).strip().lower() == args.tier_filter]
    winners = sorted(
        winners,
        key=lambda x: (float(x.get("profit_score", 0.0)), float(x.get("revenue", 0.0)), int(x.get("sales", 0))),
        reverse=True,
    )[: max(1, args.limit)]
    winners = [w for w in winners if float(w.get("profit_score", 0.0)) >= float(args.min_profit_score)]
    sales_total = sum(int(w.get("sales", 0)) for w in winners)
    ok = len(winners) > 0 and sales_total >= int(args.min_sales)
    result = {
        "picked": len(winners),
        "winners": winners,
        "tier_filter": args.tier_filter,
        "min_sales": int(args.min_sales),
        "min_profit_score": float(args.min_profit_score),
        "sales_total": int(sales_total),
        "decision": "scale_top_winners" if ok else "insufficient_data",
    }

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Revenue Winner Pick",
        "",
        f"- decision: {result['decision']}",
        f"- picked: {result['picked']}",
        "",
        "## Winners",
    ]
    for w in winners:
        lines.append(
            f"- run_id={w.get('run_id')} profit_score={w.get('profit_score')} revenue={w.get('revenue')} sales={w.get('sales')}"
        )
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
