# Data Integrity Evaluator — Spec (v1.0)

## Purpose
Detect broken outputs and silent corruption early.

## Inputs
- intake.json
- generated artifacts (classification/routing/gate/audit)
- optional: file hashes

## Checks (minimum viable)
- JSON schema validation for artifacts
- Required fields present (case_id consistency)
- Hash list completeness if assets present
- Audit contains required event types
- Deterministic re-run: same input -> same classification category, same gate boolean

## Output
- integrity_result.json:
  - pass: bool
  - failures: list[str]
  - warnings: list[str]
  - metrics: dict
