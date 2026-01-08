#!/usr/bin/env python3
"""Phase 3.2 Triage Runner — Test all top-10 scenarios."""

import json
import subprocess
from pathlib import Path


def load_scenarios():
    """Load all scenarios from JSONL."""
    with open("eval/baseline/scenarios_merged.jsonl") as f:
        return [json.loads(line) for line in f if line.strip()]


def run_scenario(scenario_id, scenario, out_dir="eval_out_triage"):
    """Run single scenario, return results."""
    cmd = scenario["input"]["command"]
    expected_exit = scenario["expect"]["exit_code"]
    expected_contains = scenario["expect"].get("contains", [])

    # Create output dir
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    log_path = Path(out_dir) / f"{scenario_id}.txt"

    # Run command
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        actual_exit = result.returncode
        output = result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        actual_exit = 124  # timeout
        output = "TIMEOUT"
    except Exception as e:
        actual_exit = -1
        output = str(e)

    # Write log
    log_path.write_text(output, encoding="utf-8")

    # Check for expected markers
    marker_found = None
    if expected_contains:
        for marker in expected_contains:
            if marker.lower() in output.lower():
                marker_found = marker
                break

    # Classify
    classification = None
    if actual_exit == expected_exit:
        if expected_exit == 0:
            classification = "SUCCESS"
        elif expected_exit == 2:
            classification = "EXPECTED_FAIL"
        else:
            classification = "SUCCESS"  # Exit matches
    else:
        classification = "REAL_BUG"

    return {
        "id": scenario_id,
        "actual_exit": actual_exit,
        "expected_exit": expected_exit,
        "marker_found": marker_found,
        "output_snippet": output[:100].replace("\n", " "),
        "classification": classification,
        "log_path": str(log_path),
    }


def main():
    """Run all top-10 scenarios."""
    # Top 10
    top_10 = [
        "blocklist_001",
        "bootstrap_002",
        "cleanup_004",
        "csvregister_003",
        "edgecase_blocklist_nested_027",
        "edgecase_case_pack_missing_schema_020",
        "edgecase_connector_api_rate_limit_018",
        "edgecase_corrupted_csv_004",
        "edgecase_db_connection_002",
        "edgecase_disk_full_003",
    ]

    scenarios = load_scenarios()
    scenario_map = {s["id"]: s for s in scenarios}

    results = []
    for i, sid in enumerate(top_10, 1):
        if sid not in scenario_map:
            print(f"{i:2d}. {sid}: NOT FOUND")
            continue

        scenario = scenario_map[sid]
        print(f"{i:2d}. Testing {sid}...", end=" ", flush=True)

        result = run_scenario(sid, scenario)
        results.append(result)

        print(f"exit={result['actual_exit']} (expect {result['expected_exit']}) class={result['classification']}")

    # Write summary
    summary = Path("PHASE_3_2_TRIAGE_SUMMARY.json")
    summary.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nResults saved: {summary}")

    # Print quick table
    print("\nTRIAGE SUMMARY:")
    print("-" * 100)
    for r in results:
        status = "✓" if r["actual_exit"] == r["expected_exit"] else "✗"
        print(
            f"{status} {r['id']:40s} exit={r['actual_exit']:3d} (expect {r['expected_exit']:3d}) {r['classification']:12s}"
        )

    # Classification breakdown
    by_class = {}
    for r in results:
        by_class[r["classification"]] = by_class.get(r["classification"], 0) + 1
    print(f"\nBREAKDOWN: {by_class}")


if __name__ == "__main__":
    main()
