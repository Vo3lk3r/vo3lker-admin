#!/usr/bin/env python3
"""Check which responses have wrong counts type."""

import json

with open("eval/responses.json") as f:
    responses = json.load(f)

bad_counts = []
bad_validation = []

for i, r in enumerate(responses):
    counts = r.get("counts")
    validation_results = r.get("validation_results")

    if not isinstance(counts, dict):
        bad_counts.append((i, r.get("query_id"), type(counts).__name__, counts))

    if not isinstance(validation_results, dict):
        bad_validation.append((i, r.get("query_id"), type(validation_results).__name__))

print(f"❌ {len(bad_counts)} responses with bad 'counts' type:")
for idx, qid, typ, val in bad_counts[:10]:
    print(f"  [{idx}] {qid}: {typ} = {val!r}")

print(f"\n❌ {len(bad_validation)} responses with bad 'validation_results' type:")
for idx, qid, typ in bad_validation[:10]:
    print(f"  [{idx}] {qid}: {typ}")

if not bad_counts and not bad_validation:
    print("✅ All responses have correct types!")
