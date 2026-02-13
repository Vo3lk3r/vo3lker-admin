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


def _build(conversion: dict) -> dict:
    clicks = int(conversion.get("clicks", 0))
    leads = int(conversion.get("leads", 0))
    sales = int(conversion.get("sales", 0))
    c2l = float(conversion.get("click_to_lead_rate", 0.0))
    l2s = float(conversion.get("lead_to_sale_rate", 0.0))
    s2c = float(conversion.get("sale_per_click_rate", 0.0))

    drop_click_to_lead = max(0, clicks - leads)
    drop_lead_to_sale = max(0, leads - sales)
    dominant_stage = "none"
    if drop_click_to_lead >= drop_lead_to_sale and drop_click_to_lead > 0:
        dominant_stage = "click_to_lead"
    elif drop_lead_to_sale > 0:
        dominant_stage = "lead_to_sale"

    reasons: list[str] = []
    actions: list[str] = []
    if dominant_stage == "click_to_lead":
        reasons += ["cta_promise_mismatch", "landing_page_intent_gap", "description_opening_not_specific"]
        actions += [
            "rewrite_first_2_description_lines_to_match_hook_and_offer",
            "pin_comment_with_single_next_step_and_link",
            "reduce_choice_overload_in_cta_links",
        ]
    elif dominant_stage == "lead_to_sale":
        reasons += ["offer_clarity_gap", "pricing_objection_unhandled", "low_urgency"]
        actions += [
            "add_offer_faq_block_to_description",
            "add_risk_reversal_copy_without_hard_claims",
            "add_deadline_or_bonus_for_decision",
        ]
    else:
        actions += ["increase_total_click_volume_for_statistical_confidence"]

    winner_rows = []
    style_bucket: dict[str, dict[str, float]] = {}
    for row in conversion.get("top_winners", []) or []:
        style = str(row.get("style", "unknown"))
        if style not in style_bucket:
            style_bucket[style] = {"clicks": 0.0, "leads": 0.0, "sales": 0.0, "revenue": 0.0, "runs": 0.0}
        style_bucket[style]["clicks"] += int(row.get("clicks", 0))
        style_bucket[style]["leads"] += int(row.get("leads", 0))
        style_bucket[style]["sales"] += int(row.get("sales", 0))
        style_bucket[style]["revenue"] += float(row.get("revenue", 0.0))
        style_bucket[style]["runs"] += 1
        winner_rows.append(
            {
                "run_id": row.get("run_id"),
                "style": style,
                "clicks": int(row.get("clicks", 0)),
                "leads": int(row.get("leads", 0)),
                "sales": int(row.get("sales", 0)),
                "revenue": float(row.get("revenue", 0.0)),
            }
        )

    style_breakdown = []
    anomalies: list[str] = []
    for style, b in style_bucket.items():
        clicks_s = int(b["clicks"])
        leads_s = int(b["leads"])
        sales_s = int(b["sales"])
        c2l_style = leads_s / max(1, clicks_s)
        l2s_style = sales_s / max(1, leads_s)
        if sales_s > leads_s and leads_s > 0:
            anomalies.append(f"style:{style}:sales_gt_leads")
        if leads_s > clicks_s and clicks_s > 0:
            anomalies.append(f"style:{style}:leads_gt_clicks")
        style_breakdown.append(
            {
                "style": style,
                "runs": int(b["runs"]),
                "clicks": clicks_s,
                "leads": leads_s,
                "sales": sales_s,
                "revenue": round(float(b["revenue"]), 2),
                "click_to_lead_rate": round(min(1.0, c2l_style), 3),
                "lead_to_sale_rate": round(min(1.0, l2s_style), 3),
            }
        )
    style_breakdown.sort(key=lambda x: (x["sales"], x["revenue"]), reverse=True)
    confidence = round(min(1.0, (clicks + leads + sales) / 40.0), 3)

    return {
        "funnel": {"clicks": clicks, "leads": leads, "sales": sales, "click_to_lead_rate": round(c2l, 3), "lead_to_sale_rate": round(l2s, 3), "sale_per_click_rate": round(s2c, 3)},
        "dropoff": {"click_to_lead": drop_click_to_lead, "lead_to_sale": drop_lead_to_sale, "dominant_stage": dominant_stage},
        "analysis_confidence": confidence,
        "reasons": reasons[:6],
        "actions": actions[:8],
        "winner_rows": winner_rows[:10],
        "style_breakdown": style_breakdown,
        "data_anomalies": anomalies[:20],
    }


def _write_md(path: Path, payload: dict) -> None:
    f = payload.get("funnel", {})
    d = payload.get("dropoff", {})
    lines = [
        "# Funnel Dropoff Report",
        "",
        f"- clicks/leads/sales: {f.get('clicks', 0)}/{f.get('leads', 0)}/{f.get('sales', 0)}",
        f"- rates c2l/l2s/s2c: {f.get('click_to_lead_rate', 0)}/{f.get('lead_to_sale_rate', 0)}/{f.get('sale_per_click_rate', 0)}",
        f"- dropoff click_to_lead: {d.get('click_to_lead', 0)}",
        f"- dropoff lead_to_sale: {d.get('lead_to_sale', 0)}",
        f"- dominant_stage: {d.get('dominant_stage', 'none')}",
        f"- analysis_confidence: {payload.get('analysis_confidence', 0)}",
        "",
        "## Likely Reasons",
    ]
    for reason in payload.get("reasons", []):
        lines.append(f"- {reason}")
    lines.extend(["", "## Actions"])
    for action in payload.get("actions", []):
        lines.append(f"- {action}")
    lines.extend(["", "## Style Breakdown"])
    for row in payload.get("style_breakdown", []):
        lines.append(
            f"- {row['style']}: runs={row['runs']} clicks={row['clicks']} leads={row['leads']} sales={row['sales']} revenue={row['revenue']} c2l={row['click_to_lead_rate']} l2s={row['lead_to_sale_rate']}"
        )
    lines.extend(["", "## Data Anomalies"])
    for row in payload.get("data_anomalies", []):
        lines.append(f"- {row}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze click->lead->sale dropoff and propose fixes.")
    parser.add_argument("--conversion", default="output/autopilot/conversion_report.json")
    parser.add_argument("--json-out", default="output/autopilot/funnel_dropoff_report.json")
    parser.add_argument("--md-out", default="output/autopilot/funnel_dropoff_report.md")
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
