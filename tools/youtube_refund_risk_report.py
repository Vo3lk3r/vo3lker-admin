from __future__ import annotations

import argparse
import json
from pathlib import Path

RISK_TERMS = ["garantie", "sicher", "immer", "ohne risiko", "verdoppeln", "schnell reich"]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build(conversion: dict) -> dict:
    rows = []
    for winner in conversion.get("top_winners", []) or []:
        topic = str(winner.get("topic", "")).lower()
        claim_hits = sum(1 for t in RISK_TERMS if t in topic)
        leads = int(winner.get("leads", 0))
        sales = int(winner.get("sales", 0))
        risk = min(
            100, claim_hits * 20 + (10 if sales > leads and leads > 0 else 0) + (15 if leads == 0 and sales > 0 else 0)
        )
        rows.append(
            {
                "run_id": winner.get("run_id"),
                "risk_score": risk,
                "claim_hits": claim_hits,
                "sales": sales,
                "leads": leads,
            }
        )
    avg = round(sum(r["risk_score"] for r in rows) / max(1, len(rows)), 2)
    actions = ["add_expectation_disclaimer_to_description", "avoid_absolute_claims_in_hook_and_thumbnail"]
    return {"winners_analyzed": len(rows), "avg_refund_risk_score": avg, "rows": rows, "actions": actions}


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Refund Risk Report",
        "",
        f"- winners_analyzed: {payload.get('winners_analyzed', 0)}",
        f"- avg_refund_risk_score: {payload.get('avg_refund_risk_score', 0)}",
        "",
        "## Rows",
    ]
    for row in payload.get("rows", []):
        lines.append(
            f"- {row['run_id']}: risk={row['risk_score']} claim_hits={row['claim_hits']} sales/leads={row['sales']}/{row['leads']}"
        )
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Estimate refund-risk signals from conversion winners.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--json-out", default="output/autopilot/refund_risk_report.json")
    parser.add_argument("--md-out", default="output/autopilot/refund_risk_report.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(_load(root / args.conversion))
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
