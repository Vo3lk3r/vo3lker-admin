"""Analyze failing scenarios to identify coverage gaps."""

import json
from collections import Counter
from pathlib import Path


def main():
    results_file = Path("eval_out/baseline_results.json")
    if not results_file.exists():
        print("❌ Results file not found. Run baseline evaluation first.")
        return

    data = json.load(results_file.open())
    failed = [r for r in data["results"] if not r["pass"]]

    print(f"📊 Failure Analysis ({len(failed)}/{data['total']} scenarios failed)")
    print("=" * 70)

    # Category distribution
    print("\n1. Failed by Category:")
    cat_counts = Counter(r["category"] for r in failed)
    for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        print(f"   {cat}: {count}")

    # Reason code distribution
    print("\n2. Top Reason Codes:")
    reason_counts = Counter()
    for r in failed:
        for rc in r.get("reason_codes", []):
            reason_counts[rc] += 1
    for reason, count in reason_counts.most_common(10):
        print(f"   {reason}: {count}")

    # Error categories
    print("\n3. Error Categories:")
    error_cats = Counter(r.get("error_category", "UNKNOWN") for r in failed)
    for cat, count in sorted(error_cats.items(), key=lambda x: -x[1]):
        print(f"   {cat}: {count}")

    # Sample failures
    print("\n4. Sample Failed Scenarios:")
    for r in failed[:5]:
        reasons = ", ".join(r.get("reason_codes", [])[:2])
        print(f"   {r['id']}: {reasons}")

    # Coverage gaps
    print("\n5. Coverage Gap Recommendations:")
    all_scenarios = data["results"]
    cat_total = Counter(r["category"] for r in all_scenarios)

    gaps = []
    for cat, failed_count in cat_counts.items():
        total_count = cat_total[cat]
        fail_rate = failed_count / total_count if total_count > 0 else 0
        if fail_rate > 0.7:  # High failure rate
            gaps.append((cat, fail_rate, total_count))

    if gaps:
        print("   High-failure categories (>70% failure rate):")
        for cat, rate, total in sorted(gaps, key=lambda x: -x[1]):
            print(f"   - {cat}: {rate:.1%} ({total} scenarios) - needs more passing scenarios")

    # Suggest new scenarios
    print("\n6. Suggested New Scenarios:")
    print("   - More passing verify scenarios (currently 10, 50% pass rate)")
    print("   - Error path coverage (invalid inputs, missing files)")
    print("   - Multi-step workflow scenarios (verify → autopilot → audit)")
    print("   - Edge cases: concurrent runs, partial failures, recovery")
    print("   - Integration: case_pack with different evidence types")


if __name__ == "__main__":
    main()
