#!/usr/bin/env python3
"""
Evaluation Response Generator für Auto-Generator Test Framework
- Lädt 15 Test-Queries aus evaluation_queries.json
- Führt Auto-Generator Scoring-Algorithmus aus
- Generiert Expected Responses für Evaluation
- Speichert in evaluation_responses.json
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def calculate_score(idea: dict[str, Any]) -> int:
    """
    Scoring algorithm (identical to demo_autogen.py):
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
    elif status == "drafted":
        score += 5
    else:
        score += 3

    # Market factors (conversion rate, traffic, risk)
    conversion = idea.get("conversion_rate", 0)
    traffic = idea.get("traffic_monthly", 0)
    risk = idea.get("risk", 5)

    market_score = min(15, max(0, int(conversion * 100 + traffic / 200 - risk)))
    score += market_score

    return min(100, max(0, score))


def generate_decision(idea: dict[str, Any], score: int) -> dict[str, Any]:
    """Generate a decision from a scored idea"""
    status = "GO" if score >= 70 else ("CONDITIONAL" if score >= 50 else "NO-GO")

    # Forecast: baseline_3m = score × 50
    baseline_3m = score * 50
    baseline_6m = baseline_3m * 2
    baseline_12m = baseline_6m * 2

    conservative = int(baseline_3m * 0.7)
    optimistic = int(baseline_3m * 1.5)

    return {
        "response_id": f"R_{idea['idea_id']}",
        "query_id": idea.get("query_id"),
        "idea_id": idea["idea_id"],
        "title": idea["title"],
        "generated_at": datetime.now().isoformat(),
        "decision": {
            "status": status,
            "score": score,
            "reasoning": {
                "category_score": int(idea.get("category", 0)),
                "detail_score": min(25, len(idea.get("description", "")) // 10),
                "ownership_score": 20 if idea.get("owner") else 5,
                "status_score": 10
                if idea.get("status") == "reviewed"
                else 7
                if idea.get("status") == "analyzed"
                else 5,
                "market_score": min(
                    15,
                    max(
                        0,
                        int(
                            idea.get("conversion_rate", 0) * 100
                            + idea.get("traffic_monthly", 0) / 200
                            - idea.get("risk", 5)
                        ),
                    ),
                ),
            },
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
            "price_eur": idea.get("price_eur"),
            "conversion_rate": idea.get("conversion_rate"),
            "traffic_monthly": idea.get("traffic_monthly"),
        },
    }


def main():
    """Main function"""
    print("\n" + "=" * 70)
    print("🚀 EVALUATION RESPONSE GENERATOR")
    print("=" * 70)
    print()

    # Load queries
    queries_path = Path("eval/evaluation_queries.json")
    if not queries_path.exists():
        print(f"❌ Queries file not found: {queries_path}")
        return

    with open(queries_path, encoding="utf-8") as f:
        queries = json.load(f)

    print(f"📝 Loaded {len(queries)} test queries")
    print()

    # Generate responses
    responses = []
    score_distribution = {"GO": 0, "CONDITIONAL": 0, "NO-GO": 0}

    print("🔄 Processing queries...")
    print()

    for query in queries:
        score = calculate_score(query)
        decision = generate_decision(query, score)
        responses.append(decision)

        status = decision["decision"]["status"]
        score_distribution[status] += 1

        status_emoji = "✅" if status == "GO" else "🟡" if status == "CONDITIONAL" else "🔴"
        print(
            f"{status_emoji} {query['query_id']}: {query['idea_id']:<20} | Score: {score:3d}/100 | Status: {status:<12}"
        )

    print()
    print("=" * 70)
    print("📊 SCORE DISTRIBUTION")
    print("=" * 70)
    print(f"✅ GO (70+):           {score_distribution['GO']:2d} products")
    print(f"🟡 CONDITIONAL (50-69): {score_distribution['CONDITIONAL']:2d} products")
    print(f"🔴 NO-GO (<50):        {score_distribution['NO-GO']:2d} products")
    print()

    # Save responses
    responses_path = Path("eval/evaluation_responses.json")
    with open(responses_path, "w", encoding="utf-8") as f:
        json.dump(responses, f, indent=2, ensure_ascii=False)

    print(f"✅ Responses saved to: {responses_path}")
    print(f"   Total responses: {len(responses)}")
    print()

    # Generate summary
    summary = {
        "generated_at": datetime.now().isoformat(),
        "total_responses": len(responses),
        "score_distribution": score_distribution,
        "average_score": sum(r["decision"]["score"] for r in responses) / len(responses) if responses else 0,
        "responses": [
            {
                "response_id": r["response_id"],
                "query_id": r["query_id"],
                "idea_id": r["idea_id"],
                "title": r["title"],
                "score": r["decision"]["score"],
                "status": r["decision"]["status"],
            }
            for r in responses
        ],
    }

    summary_path = Path("eval/evaluation_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"✅ Summary saved to: {summary_path}")
    print()

    print("=" * 70)
    print("✨ RESPONSE GENERATION COMPLETE!")
    print("=" * 70)
    print()


if __name__ == "__main__":
    main()
