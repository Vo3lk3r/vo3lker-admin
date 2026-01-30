#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

STAGES = ["IDEA", "RESEARCHED", "CALCULATED", "PREPARED", "READY_FOR_APPROVAL", "ARCHIVED"]
AMPELS = ["green", "yellow", "red"]
RISK_LEVELS = ["LOW", "MEDIUM", "HIGH"]


@dataclass
class IdeaRow:
    idea_id: str
    title: str
    format: str
    price_eur: float
    hours: float
    risk_level: str
    traffic_monthly: int
    conversion_rate: float
    refund_rate: float
    platform_fee_percent: float
    cashflow: float
    scalability: float
    reusability: float
    complexity: float
    risk: float
    notes: str
    stage: str


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def calc_forecast(
    price_eur: float, traffic_monthly: int, conversion_rate: float, refund_rate: float, platform_fee_percent: float
) -> dict:
    cr = clamp01(conversion_rate)
    rr = clamp01(refund_rate)
    fee = clamp01(platform_fee_percent)
    gross = price_eur * traffic_monthly * cr
    net = gross * (1 - rr) * (1 - fee)
    return {
        "gross_revenue": round(gross, 2),
        "monthly_net": round(net, 2),
        "yearly_net": round(net * 12, 2),
    }


def calc_score(
    cashflow: float, scalability: float, reusability: float, complexity: float, risk: float
) -> tuple[float, str]:
    total = cashflow + scalability + reusability - 0.8 * complexity - 1.2 * risk
    total = round(total, 2)
    if total >= 18:
        return total, "green"
    if total >= 12:
        return total, "yellow"
    return total, "red"


def render_template(tpl: str, mapping: dict) -> str:
    out = tpl
    for k, v in mapping.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def read_ideas(path: Path) -> list[IdeaRow]:
    rows: list[IdeaRow] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        required = {
            "idea_id",
            "title",
            "format",
            "price_eur",
            "hours",
            "risk_level",
            "traffic_monthly",
            "conversion_rate",
            "refund_rate",
            "platform_fee_percent",
            "cashflow",
            "scalability",
            "reusability",
            "complexity",
            "risk",
            "notes",
            "stage",
        }
        missing = required - set(r.fieldnames or [])
        if missing:
            raise SystemExit(f"ideas_queue.csv missing columns: {sorted(missing)}")
        for d in r:
            if not d.get("idea_id") or not d.get("title"):
                continue
            rows.append(
                IdeaRow(
                    idea_id=d["idea_id"].strip(),
                    title=d["title"].strip(),
                    format=(d.get("format") or "").strip(),
                    price_eur=float(d["price_eur"] or 0),
                    hours=float(d["hours"] or 0),
                    risk_level=(d["risk_level"] or "MEDIUM").strip().upper(),
                    traffic_monthly=int(float(d["traffic_monthly"] or 0)),
                    conversion_rate=float(d["conversion_rate"] or 0),
                    refund_rate=float(d["refund_rate"] or 0),
                    platform_fee_percent=float(d["platform_fee_percent"] or 0),
                    cashflow=float(d["cashflow"] or 0),
                    scalability=float(d["scalability"] or 0),
                    reusability=float(d["reusability"] or 0),
                    complexity=float(d["complexity"] or 0),
                    risk=float(d["risk"] or 0),
                    notes=(d.get("notes") or "").strip(),
                    stage=(d.get("stage") or "IDEA").strip().upper(),
                )
            )
    return rows


def main():
    import argparse

    ap = argparse.ArgumentParser(description="Auto-generate decision packs from ideas_queue.csv (offline).")
    ap.add_argument("--ideas", required=True, help="Path to ideas_queue.csv")
    ap.add_argument("--outdir", required=True, help="Output directory (e.g., 99_OUT)")
    ap.add_argument("--week", default="", help="Week label for weekly report (e.g., KW-05)")
    ap.add_argument("--target_hourly", type=float, default=25.0, help="Target hourly rate for min price rule")
    args = ap.parse_args()

    ideas_path = Path(args.ideas)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    tpl_path = ideas_path.parent.parent / "04_OUTPUTS" / "decision_md_template.md"
    if not tpl_path.exists():
        raise SystemExit(f"Template not found: {tpl_path}")
    tpl = tpl_path.read_text(encoding="utf-8")

    ideas = read_ideas(ideas_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    candidates_dir = outdir / "candidates"
    candidates_dir.mkdir(parents=True, exist_ok=True)

    products_rows = []
    decisions_rows = []
    top = []

    for it in ideas:
        score, ampel = calc_score(it.cashflow, it.scalability, it.reusability, it.complexity, it.risk)
        fc = calc_forecast(
            it.price_eur, it.traffic_monthly, it.conversion_rate, it.refund_rate, it.platform_fee_percent
        )

        if it.risk_level == "HIGH":
            recommendation = "verwerfen"
        else:
            recommendation = "weiter" if ampel == "green" else ("warten" if ampel == "yellow" else "verwerfen")

        min_price_rule = round(it.hours * float(args.target_hourly), 2)

        decision = {
            "idea_id": it.idea_id,
            "product_name": it.title,
            "format": it.format,
            "stage": "CALCULATED",
            "score": score,
            "ampel": ampel,
            "risk_level": it.risk_level,
            "forecast": fc,
            "inputs": {
                "price_eur": it.price_eur,
                "hours": it.hours,
                "traffic_monthly": it.traffic_monthly,
                "conversion_rate": it.conversion_rate,
                "refund_rate": it.refund_rate,
                "platform_fee_percent": it.platform_fee_percent,
                "target_hourly": float(args.target_hourly),
            },
            "factors": {
                "cashflow": it.cashflow,
                "scalability": it.scalability,
                "reusability": it.reusability,
                "complexity": it.complexity,
                "risk": it.risk,
            },
            "min_price_rule": min_price_rule,
            "recommendation": recommendation,
            "notes": it.notes,
            "generated_at": now,
        }

        cdir = candidates_dir / it.idea_id
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "decision.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")

        md = render_template(
            tpl,
            {
                "product_name": it.title,
                "ampel": ampel,
                "score": score,
                "price_eur": it.price_eur,
                "traffic_monthly": it.traffic_monthly,
                "conversion_rate": it.conversion_rate,
                "refund_rate": it.refund_rate,
                "platform_fee_percent": it.platform_fee_percent,
                "monthly_net": fc["monthly_net"],
                "yearly_net": fc["yearly_net"],
                "hours": it.hours,
                "min_price_rule": min_price_rule,
                "cashflow": it.cashflow,
                "scalability": it.scalability,
                "reusability": it.reusability,
                "complexity": it.complexity,
                "risk": it.risk,
                "recommendation": recommendation,
                "notes": it.notes or "-",
            },
        )
        (cdir / "decision.md").write_text(md, encoding="utf-8")

        products_rows.append(
            {
                "product_id": it.idea_id,
                "title": it.title,
                "stage": "CALCULATED",
                "score": score,
                "ampel": ampel,
                "monthly_net": fc["monthly_net"],
                "yearly_net": fc["yearly_net"],
                "risk_level": it.risk_level,
                "last_updated": now,
            }
        )

        decisions_rows.append(
            {
                "decision_id": f"D-{it.idea_id}-{datetime.now().strftime('%Y%m%d')}",
                "product_id": it.idea_id,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "decision": recommendation,
                "reason": "autogen_v1_2",
                "approved_by": "",
            }
        )

        top.append((fc["monthly_net"], it.title, ampel, it.idea_id, recommendation))

    # Sort top by monthly_net desc
    top.sort(key=lambda x: x[0], reverse=True)
    top3 = top[:3]

    # Write proposed registers
    prod_out = outdir / "products_register_proposed.csv"
    with prod_out.open("w", encoding="utf-8", newline="") as f:
        wri = csv.DictWriter(
            f,
            fieldnames=[
                "product_id",
                "title",
                "stage",
                "score",
                "ampel",
                "monthly_net",
                "yearly_net",
                "risk_level",
                "last_updated",
            ],
        )
        wri.writeheader()
        wri.writerows(products_rows)

    dec_out = outdir / "decisions_register_proposed.csv"
    with dec_out.open("w", encoding="utf-8", newline="") as f:
        wri = csv.DictWriter(f, fieldnames=["decision_id", "product_id", "date", "decision", "reason", "approved_by"])
        wri.writeheader()
        wri.writerows(decisions_rows)

    # Weekly report
    week = args.week or ""
    report_lines = [
        f"# Co-Worker Wochenbericht ({week})",
        "",
        "## KPI",
        f"- Ideen verarbeitet: {len(ideas)}",
        f"- Kandidaten erzeugt: {len(ideas)}",
        "",
        "## Top 3 Kandidaten (nach Netto/Monat)",
    ]
    if top3:
        for i, (mn, title, ampel, iid, rec) in enumerate(top3, start=1):
            report_lines.append(
                f"{i}) **{title}** ({iid}) — Ampel **{ampel}** — **{mn} €/Monat** — Empfehlung: **{rec}**"
            )
    else:
        report_lines.append("- (keine Daten)")
    report_lines += [
        "",
        "## Output",
        "- candidates/<idea_id>/decision.md",
        "- candidates/<idea_id>/decision.json",
        "- products_register_proposed.csv",
        "- decisions_register_proposed.csv",
    ]
    (outdir / "weekly_report.md").write_text("\n".join(report_lines), encoding="utf-8")

    print(f"OK: Generated {len(ideas)} candidates into {outdir}")


if __name__ == "__main__":
    main()
