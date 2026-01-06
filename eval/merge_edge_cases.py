#!/usr/bin/env python3
"""
Merge edge_cases.json into queries.json for expanded evaluation dataset.
Run: python eval/merge_edge_cases.py
"""

import json
from pathlib import Path

def merge_edge_cases():
    """Load edge cases and merge into main queries.json"""

    repo_root = Path(__file__).parent.parent
    queries_path = repo_root / "eval" / "queries.json"
    edge_cases_path = repo_root / "eval" / "edge_cases.json"

    # Load existing queries
    with open(queries_path) as f:
        queries = json.load(f)

    # Load edge cases
    with open(edge_cases_path) as f:
        edge_cases = json.load(f)

    print(f"Current queries: {len(queries)}")
    print(f"New edge cases: {len(edge_cases)}")

    # Merge (avoiding duplicates by query_id)
    existing_ids = {q.get("query_id") for q in queries}
    merged_count = 0

    for case in edge_cases:
        if case.get("query_id") not in existing_ids:
            queries.append(case)
            merged_count += 1

    # Save merged queries
    with open(queries_path, "w") as f:
        json.dump(queries, f, indent=2, ensure_ascii=False)

    print(f"Merged: {merged_count} edge cases")
    print(f"Total queries: {len(queries)}")
    print(f"✅ Saved to {queries_path}")

if __name__ == "__main__":
    merge_edge_cases()
