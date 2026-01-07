#!/usr/bin/env python3
"""Debug responses to find the type mismatches."""

import json
from pathlib import Path

with open('eval/responses.json') as f:
    responses = json.load(f)

# Check responses 51-75 für problematische Typen
problem_indexes = [51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75]

print("Checking problematic responses...\n")
issues_found = False

for idx in problem_indexes[:5]:  # Check first 5
    r = responses[idx]
    print(f"Response {idx} ({r.get('query_id')}):")

    # Check field types
    for field in ['validation_results', 'counts', 'expected_steps', 'steps_executed', 'artifacts']:
        val = r.get(field)
        typ = type(val).__name__
        print(f"  {field}: {typ}")

        # Flag issues
        if field == 'validation_results' and not isinstance(val, dict):
            print(f"    ⚠️  WRONG TYPE! Expected dict, got {typ}: {val!r}")
            issues_found = True
        if field == 'counts' and not isinstance(val, dict):
            print(f"    ⚠️  WRONG TYPE! Expected dict, got {typ}: {val!r}")
            issues_found = True
        if field == 'expected_steps' and not isinstance(val, list):
            print(f"    ⚠️  WRONG TYPE! Expected list, got {typ}: {val!r}")
            issues_found = True
        if field == 'steps_executed' and not isinstance(val, (list, type(None))):
            print(f"    ⚠️  WRONG TYPE! Expected list or None, got {typ}: {val!r}")
            issues_found = True

    print()

if not issues_found:
    print("✅ All checked responses have correct types!")
else:
    print("\n❌ Type mismatches found - normalizer needs fix")
