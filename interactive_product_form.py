#!/usr/bin/env python3
"""
Interactive Product Idea Input Form für CoWorker V1.2
- Benutzerfreundliche Eingabe neuer Produktideen
- Validierung der Eingaben
- Speicherung in ideas_queue.csv
- Integration mit Auto-Generator
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import Any


def clear_screen():
    """Clear terminal"""
    import os

    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    """Print beautiful header"""
    print("\n" + "=" * 70)
    print("🚀 CoWorker V1.2 - INTERACTIVE PRODUCT IDEA INPUT")
    print("=" * 70)
    print()


def print_example():
    """Show example product"""
    print("📋 EXAMPLE: AI-Copywriting Tool")
    print("   Category: SaaS / B2B Tools (28/30)")
    print("   Price: €47.00")
    print("   Conversion Rate: 8% (0.08)")
    print("   Monthly Traffic: 1200 visitors")
    print()


def get_product_idea() -> dict[str, Any]:
    """Interactive form to gather product idea"""

    print("💡 Enter your product idea details:")
    print()

    # Basic info
    idea_id = input("🔹 Product ID (e.g., PROD-001): ").strip().upper()
    if not idea_id:
        idea_id = f"PROD-{datetime.now().strftime('%Y%m%d%H%M')}"

    title = input("🔹 Product Title: ").strip()
    if not title:
        print("❌ Title is required!")
        return {}

    description = input("🔹 Description (2+ sentences): ").strip()
    if len(description) < 20:
        print("❌ Description too short (min 20 chars)!")
        return {}

    # Category (0-30 scale)
    try:
        category = int(input("🔹 Category Score (0-30, e.g., 25): ").strip() or "20")
        category = min(30, max(0, category))
    except ValueError:
        category = 20

    # Pricing
    try:
        price = float(input("🔹 Price in EUR (e.g., 47.00): ").strip() or "29.99")
        price = max(0, price)
    except ValueError:
        price = 29.99

    # Market metrics
    try:
        conversion = float(input("🔹 Expected Conversion Rate (0-1, e.g., 0.08): ").strip() or "0.05")
        conversion = min(1.0, max(0, conversion))
    except ValueError:
        conversion = 0.05

    try:
        traffic = int(input("🔹 Expected Monthly Traffic (e.g., 1000): ").strip() or "500")
        traffic = max(0, traffic)
    except ValueError:
        traffic = 500

    # Status
    status = "new"

    # Owner
    owner = input("🔹 Owner/Team (e.g., team_product): ").strip()
    if not owner:
        owner = "team_general"

    # Risk
    try:
        risk = int(input("🔹 Risk Level (1=low, 5=high, default 2): ").strip() or "2")
        risk = min(5, max(1, risk))
    except ValueError:
        risk = 2

    # Complexity
    try:
        complexity = int(input("🔹 Complexity (1=simple, 5=complex, default 3): ").strip() or "3")
        complexity = min(5, max(1, complexity))
    except ValueError:
        complexity = 3

    # Refund rate
    try:
        refund_rate = float(input("🔹 Expected Refund Rate (0-1, e.g., 0.05): ").strip() or "0.05")
        refund_rate = min(1.0, max(0, refund_rate))
    except ValueError:
        refund_rate = 0.05

    # Scalability (1-5)
    try:
        scalability = int(input("🔹 Scalability (1=not scalable, 5=highly scalable, default 4): ").strip() or "4")
        scalability = min(5, max(1, scalability))
    except ValueError:
        scalability = 4

    # Reusability (1-5)
    try:
        reusability = int(input("🔹 Reusability (1=unique, 5=very reusable, default 4): ").strip() or "4")
        reusability = min(5, max(1, reusability))
    except ValueError:
        reusability = 4

    # Notes
    notes = input("🔹 Additional Notes (optional): ").strip()

    # Calculate derived fields
    hours_estimate = complexity * 30  # 30-150 hours
    cashflow_estimate = int(traffic * conversion * price * (1 - refund_rate))
    platform_fee_percent = 0.35

    idea = {
        "idea_id": idea_id,
        "title": title,
        "description": description,
        "category": category,
        "stage": 2,  # Entered stage
        "status": status,
        "owner": owner,
        "price_eur": price,
        "refund_rate": refund_rate,
        "conversion_rate": conversion,
        "traffic_monthly": traffic,
        "platform_fee_percent": platform_fee_percent,
        "cashflow_estimate": cashflow_estimate,
        "hours_estimate": hours_estimate,
        "complexity": complexity,
        "scalability": scalability,
        "reusability": reusability,
        "risk": risk,
        "risk_level": "low" if risk <= 2 else ("medium" if risk <= 3 else "high"),
        "notes": notes,
        "format": "SaaS" if price > 30 else "Digital",
        "created_at": datetime.now().isoformat(),
    }

    return idea


def save_idea_to_csv(idea: dict[str, Any], csv_path: Path = None):
    """Save idea to CSV"""
    if not csv_path:
        csv_path = Path("input_ideas.csv")

    csv_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "idea_id",
        "title",
        "description",
        "category",
        "stage",
        "status",
        "owner",
        "price_eur",
        "refund_rate",
        "conversion_rate",
        "traffic_monthly",
        "platform_fee_percent",
        "cashflow_estimate",
        "hours_estimate",
        "complexity",
        "scalability",
        "reusability",
        "risk",
        "risk_level",
        "notes",
        "format",
        "created_at",
    ]

    file_exists = csv_path.exists()

    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(idea)

    return csv_path


def main():
    """Main interactive loop"""
    clear_screen()
    print_header()

    print("📝 Welcome to the CoWorker V1.2 Product Idea Input System!")
    print()

    ideas_entered = []

    while True:
        print_example()

        idea = get_product_idea()

        if not idea:
            print("\n❌ Could not create idea. Try again.")
            continue

        print("\n" + "-" * 70)
        print("📊 IDEA SUMMARY:")
        print(f"   ID: {idea['idea_id']}")
        print(f"   Title: {idea['title']}")
        print(f"   Category Score: {idea['category']}/30")
        print(f"   Expected Cashflow: €{idea['cashflow_estimate']:,}")
        print(f"   Complexity: {idea['complexity']}/5")
        print(f"   Owner: {idea['owner']}")
        print()

        # Save
        csv_path = save_idea_to_csv(idea)
        print(f"✅ Idea saved to: {csv_path}")
        ideas_entered.append(idea)

        print()
        add_another = input("Add another idea? (y/n): ").strip().lower()
        if add_another != "y":
            break

        print()

    # Summary
    print("\n" + "=" * 70)
    print("📋 SESSION SUMMARY")
    print("=" * 70)
    print(f"Total ideas entered: {len(ideas_entered)}")
    print()

    for idea in ideas_entered:
        print(f"✅ {idea['idea_id']}: {idea['title']} (€{idea['cashflow_estimate']:,} potential)")

    print()
    print("🚀 Next: Run the Auto-Generator on your ideas!")
    print()
    print("   Command:")
    print("   python demo_autogen.py")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Exiting... Your ideas were saved!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
