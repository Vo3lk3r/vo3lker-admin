from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _read(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build compact profit dashboard JSON/MD from autopilot reports.")
    parser.add_argument("--out-json", default="output/autopilot/profit_dashboard.json")
    parser.add_argument("--out-md", default="output/autopilot/profit_dashboard.md")
    args = parser.parse_args()

    root = _repo_root()
    conversion = _read(root / "output/autopilot/conversion_report.json")
    monetization = _read(root / "output/autopilot/monetization_audit.json")
    readiness = _read(root / "output/autopilot/publish_readiness.json")
    winners = _read(root / "output/autopilot/revenue_winner_pick.json")

    payload = {
        "conversion_readiness": conversion.get("conversion_readiness", 0),
        "monetization_readiness": monetization.get("monetization_readiness", 0),
        "publish_ready_rate": readiness.get("publish_ready_rate", 0.0),
        "revenue_total": conversion.get("revenue_total", 0.0),
        "clicks": conversion.get("clicks", 0),
        "leads": conversion.get("leads", 0),
        "sales": conversion.get("sales", 0),
        "winner_count": winners.get("picked", 0),
        "winner_run_ids": [w.get("run_id") for w in winners.get("winners", []) if w.get("run_id")],
    }

    out_json = root / args.out_json
    out_md = root / args.out_md
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Profit Dashboard",
        "",
        f"- conversion_readiness: {payload['conversion_readiness']}/100",
        f"- monetization_readiness: {payload['monetization_readiness']}/100",
        f"- publish_ready_rate: {payload['publish_ready_rate']}",
        f"- revenue_total: {payload['revenue_total']}",
        f"- clicks/leads/sales: {payload['clicks']}/{payload['leads']}/{payload['sales']}",
        f"- winner_count: {payload['winner_count']}",
        f"- winner_run_ids: {', '.join(payload['winner_run_ids'])}",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
