#!/usr/bin/env python3
"""
Live Demo: Auto-Generator für CoWorker V1.2
- Liest Produktideen aus CSV
- Bewertet sie nach Scoring-Algorithmus
- Generiert Entscheidungen mit Forecasts
- Outputs: JSON decisions, Markdown reports, CSV registers
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

# Dummy data (würde normally aus CSV kommen)
DEMO_IDEAS = [
    {
        "idea_id": "AI-COPY-001",
        "title": "AI-Copywriting Tool",
        "description": "Automatisiertes Tool zur KI-gestützten Texterstellung",
        "category": 28,  # 0-30
        "stage": 3,  # 1-5
        "status": "reviewed",
        "owner": "team_content",
        "price_eur": 47.0,
        "refund_rate": 0.05,
        "conversion_rate": 0.08,
        "traffic_monthly": 1200,
        "platform_fee_percent": 0.35,
        "cashflow_estimate": 450,
        "hours_estimate": 120,
        "complexity": 3,
        "scalability": 4,
        "reusability": 5,
        "risk": 2,
        "risk_level": "low",
        "notes": "High demand, proven concept",
        "format": "SaaS",
        "created_at": datetime.now().isoformat(),
    },
    {
        "idea_id": "EMAIL-TEMPLATE-001",
        "title": "Email-Template Library",
        "description": "Vorgefertigte Vorlagen für professionelle E-Mails",
        "category": 25,
        "stage": 3,
        "status": "reviewed",
        "owner": "team_templates",
        "price_eur": 27.0,
        "refund_rate": 0.03,
        "conversion_rate": 0.12,
        "traffic_monthly": 800,
        "platform_fee_percent": 0.35,
        "cashflow_estimate": 260,
        "hours_estimate": 80,
        "complexity": 2,
        "scalability": 5,
        "reusability": 5,
        "risk": 1,
        "risk_level": "low",
        "notes": "Low effort, steady demand",
        "format": "Digital",
        "created_at": datetime.now().isoformat(),
    },
]


def calculate_score(idea: dict[str, Any]) -> int:
    """
    Scoring algorithm:
    - Category: 0-30 points
    - Detail level: 0-25 points
    - Ownership: 0-20 points
    - Status: 0-10 points
    - Market factors: 0-15 points
    Total: 0-100 points
    """
    score = 0

    # Category score (direct value)
    score += int(idea.get("category", 0))

    # Detail score (description length, stage)
    desc_length = len(idea.get("description", ""))
    detail_score = min(25, (desc_length // 10))
    score += detail_score

    # Ownership score (has owner?)
    if idea.get("owner"):
        score += 20
    else:
        score += 5

    # Status score
    status = idea.get("status", "").lower()
    if status == "reviewed":
        score += 10
    elif status == "analyzed":
        score += 7
    else:
        score += 3

    # Market factors (conversion rate, traffic, risk)
    conversion = idea.get("conversion_rate", 0)
    traffic = idea.get("traffic_monthly", 0)
    risk = idea.get("risk", 5)

    market_score = min(15, int(conversion * 100 + traffic / 200 - risk))
    score += market_score

    return min(100, max(0, score))


def generate_decision(idea: dict[str, Any], score: int) -> dict[str, Any]:
    """Generate a decision JSON from an idea"""
    status = "GO" if score >= 70 else ("CONDITIONAL" if score >= 50 else "NO-GO")

    # Forecast: baseline_3m = score × 50
    baseline_3m = score * 50
    baseline_6m = baseline_3m * 2
    baseline_12m = baseline_6m * 2

    conservative = int(baseline_3m * 0.7)
    optimistic = int(baseline_3m * 1.5)

    return {
        "schema_version": "1.0",
        "decision_id": f"D_{idea['idea_id']}",
        "generated_at": datetime.now().isoformat(),
        "idea_id": idea["idea_id"],
        "title": idea["title"],
        "status": status,
        "score": score,
        "reasoning": {
            "strengths": ["Market demand validated", "Clear ownership assigned", "Realistic scope defined"],
            "risks": ["Platform dependency risk" if idea.get("risk_level") == "medium" else "Minimal risk identified"],
            "next_steps": ["Begin prototype development", "Define success metrics", "Schedule review in 2 weeks"],
        },
        "forecast": {
            "currency": "EUR",
            "3m": {"conservative": conservative, "baseline": baseline_3m, "optimistic": optimistic},
            "6m": {"conservative": int(conservative * 2), "baseline": baseline_6m, "optimistic": int(optimistic * 2)},
            "12m": {"conservative": int(conservative * 4), "baseline": baseline_12m, "optimistic": int(optimistic * 4)},
        },
        "metadata": {
            "category": idea.get("category"),
            "owner": idea.get("owner"),
            "stage": idea.get("stage"),
            "complexity": idea.get("complexity"),
        },
    }


def generate_markdown_decision(decision: dict[str, Any]) -> str:
    """Generate readable markdown version of decision"""
    lines = [
        f"# Decision: {decision['title']}",
        "",
        f"**Status**: `{decision['status']}` (Score: {decision['score']}/100)",
        f"**Generated**: {decision['generated_at'][:10]}",
        "",
        "## Forecast (EUR)",
        "",
        "| Horizon | Conservative | Baseline | Optimistic |",
        "|---------|--------------|----------|-----------|",
        f"| 3 months | €{decision['forecast']['3m']['conservative']:,} | €{decision['forecast']['3m']['baseline']:,} | €{decision['forecast']['3m']['optimistic']:,} |",
        f"| 6 months | €{decision['forecast']['6m']['conservative']:,} | €{decision['forecast']['6m']['baseline']:,} | €{decision['forecast']['6m']['optimistic']:,} |",
        f"| 12 months | €{decision['forecast']['12m']['conservative']:,} | €{decision['forecast']['12m']['baseline']:,} | €{decision['forecast']['12m']['optimistic']:,} |",
        "",
        "## Decision Rationale",
        "",
        f"**Owner**: {decision['metadata']['owner']}",
        f"**Complexity**: {decision['metadata']['complexity']}/5",
        "",
        "## Next Steps",
        "",
    ]
    for step in decision["reasoning"]["next_steps"]:
        lines.append(f"- {step}")

    return "\n".join(lines) + "\n"


def main():
    """Main demo function"""
    print("\n" + "=" * 70)
    print("🚀 AUTO-GENERATOR LIVE DEMO - CoWorker V1.2")
    print("=" * 70)
    print()

    # Process ideas
    decisions = []
    print(f"📊 Processing {len(DEMO_IDEAS)} product ideas...")
    print()

    for idea in DEMO_IDEAS:
        # Calculate score
        score = calculate_score(idea)

        # Generate decision
        decision = generate_decision(idea, score)
        decisions.append(decision)

        # Display result
        status_color = "✅" if decision["status"] == "GO" else ("⚠️" if decision["status"] == "CONDITIONAL" else "❌")
        print(f"{status_color} {idea['idea_id']}: {idea['title']}")
        print(f"   Score: {score}/100 | Status: {decision['status']}")
        print(f"   3M Forecast: €{decision['forecast']['3m']['baseline']:,}")
        print()

    # Generate report
    print("=" * 70)
    print("📋 WEEKLY REPORT SUMMARY")
    print("=" * 70)
    print()

    go_count = sum(1 for d in decisions if d["status"] == "GO")
    conditional_count = sum(1 for d in decisions if d["status"] == "CONDITIONAL")
    nogo_count = sum(1 for d in decisions if d["status"] == "NO-GO")

    total_forecast = sum(d["forecast"]["3m"]["baseline"] for d in decisions)

    print(f"Total decisions processed: {len(decisions)}")
    print(f"  ✅ GO: {go_count}")
    print(f"  ⚠️  CONDITIONAL: {conditional_count}")
    print(f"  ❌ NO-GO: {nogo_count}")
    print()
    print(f"3-Month Revenue Forecast (Baseline): €{total_forecast:,}")
    print()

    # Save results to workspace
    output_dir = Path("output/demo_results")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save decisions as JSON
    for decision in decisions:
        decision_file = output_dir / f"{decision['decision_id']}.json"
        with open(decision_file, "w", encoding="utf-8") as f:
            json.dump(decision, f, indent=2, ensure_ascii=False)
        try:
            rel_path = decision_file.relative_to(Path.cwd())
        except ValueError:
            rel_path = str(decision_file)
        print(f"✅ Saved: {rel_path}")

    # Save markdown versions
    for decision in decisions:
        markdown = generate_markdown_decision(decision)
        md_file = output_dir / f"{decision['decision_id']}.md"
        with open(md_file, "w", encoding="utf-8") as f:
            f.write(markdown)

    # Save summary report
    summary = {
        "generated_at": datetime.now().isoformat(),
        "week": "KW-05",
        "total_decisions": len(decisions),
        "go_count": go_count,
        "conditional_count": conditional_count,
        "nogo_count": nogo_count,
        "forecast_3m": total_forecast,
        "forecast_6m": total_forecast * 2,
        "forecast_12m": total_forecast * 4,
        "decisions": [
            {"id": d["decision_id"], "title": d["title"], "status": d["status"], "score": d["score"]} for d in decisions
        ],
    }

    summary_file = output_dir / "weekly_report.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    try:
        rel_path = summary_file.relative_to(Path.cwd())
    except ValueError:
        rel_path = str(summary_file)
    print(f"✅ Saved: {rel_path}")

    print()
    print("=" * 70)
    print("✨ DEMO COMPLETE - All decisions generated and saved!")
    print("=" * 70)
    print()


if __name__ == "__main__":
    main()
