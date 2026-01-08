"""
Generate baseline scenarios (JSONL) from current queries.json dataset (P3-05).

This script converts the existing eval/queries.json into baseline scenarios
following the SCENARIO_CONTRACT.md specification.

Usage:
    python eval/generate_baseline_scenarios.py [--input eval/queries.json] [--output eval/baseline/scenarios.jsonl]

Output:
    eval/baseline/scenarios.jsonl - JSONL file with 80+ baseline scenarios
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List


def _normalize_scenario_id(query_id: str) -> str:
    """Convert query_id (e.g., 'verify_001') to scenario id (e.g., 'baseline_verify_001')."""
    return f"baseline_{query_id.lower().replace(' ', '_')}"


def _extract_category(query_id: str) -> str:
    """Extract category from query_id (e.g., 'verify_001' → 'verify')."""
    parts = query_id.lower().split('_')
    return parts[0] if parts else "unknown"


def _convert_query_to_scenario(query: Dict[str, Any], index: int) -> Dict[str, Any]:
    """Convert a query object to baseline scenario format.
    
    Args:
        query: Query object from eval/queries.json
        index: Index in original dataset (for deterministic ordering)
    
    Returns:
        Scenario object following SCENARIO_CONTRACT.md
    """
    query_id = query.get("query_id", f"query_{index:03d}")
    category = _extract_category(query_id)
    
    scenario = {
        "id": _normalize_scenario_id(query_id),
        "category": category,
        "input": {
            "prompt": query.get("query", ""),
            "context": query.get("description", "") or query.get("context", ""),
        },
        "expect": {
            "min_score": 0.3,  # Baseline minimum
            "must_include": query.get("expected_steps", []) if isinstance(query.get("expected_steps"), list) else [],
        },
        "meta": {
            "source": "eval/queries.json",
            "original_query_id": query_id,
            "dataset_version": "phase3_baseline",
            "index": index,
        },
    }
    
    # Add optional fields if present
    if "response" in query:
        scenario["meta"]["expected_response_hash"] = query["response"][:20] + "..." if len(str(query.get("response", ""))) > 20 else query.get("response")
    
    return scenario


def convert_queries_to_scenarios(
    input_path: Path,
    output_path: Path,
    verbose: bool = False,
) -> int:
    """Convert queries.json to baseline scenarios.jsonl.
    
    Args:
        input_path: Path to eval/queries.json
        output_path: Path to write eval/baseline/scenarios.jsonl
        verbose: Print conversion details
    
    Returns:
        Exit code (0=success, 1=error)
    """
    # Load input
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}")
        return 1
    
    try:
        queries = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse {input_path}: {e}")
        return 1
    
    if not isinstance(queries, list):
        print(f"ERROR: Expected list of queries, got {type(queries).__name__}")
        return 1
    
    # Convert queries to scenarios
    scenarios = []
    for index, query in enumerate(queries, start=1):
        if not isinstance(query, dict):
            print(f"WARNING: Query {index} is not a dict, skipping")
            continue
        
        scenario = _convert_query_to_scenario(query, index)
        scenarios.append(scenario)
        
        if verbose:
            print(f"  [{index}] {scenario['id']} ({scenario['category']})")
    
    # Write output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with output_path.open("w", encoding="utf-8") as f:
        for scenario in sorted(scenarios, key=lambda s: s["id"]):
            f.write(json.dumps(scenario) + "\n")
    
    print(f"\n✓ Converted {len(scenarios)} scenarios")
    print(f"✓ Output: {output_path}")
    print(f"\nScenario distribution by category:")
    
    by_category: Dict[str, int] = {}
    for s in scenarios:
        cat = s["category"]
        by_category[cat] = by_category.get(cat, 0) + 1
    
    for cat in sorted(by_category.keys()):
        count = by_category[cat]
        print(f"  {cat}: {count}")
    
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert eval/queries.json to baseline scenarios (P3-05)"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("eval/queries.json"),
        help="Input queries.json file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("eval/baseline/scenarios.jsonl"),
        help="Output baseline scenarios.jsonl file",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print conversion details",
    )
    
    args = parser.parse_args()
    
    print(f"Converting {args.input} → {args.output}...")
    if args.verbose:
        print("Scenarios:")
    
    return convert_queries_to_scenarios(args.input, args.output, args.verbose)


if __name__ == "__main__":
    import sys
    sys.exit(main())
