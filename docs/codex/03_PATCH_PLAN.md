# 03 Patch Plan

## Loop 2 Candidate (WIP=1)
- Issue ID: `P1-BASELINE-001`
- Target: First failing baseline test (`tests/compliance/test_cost_governance.py` or earliest reproducible failure).

## Acceptance Criteria
- Chosen failing test passes locally.
- FAST smoke subset remains green.
- Diff within budget (`<=3 files`, `<=120 LOC`).

## Rollback Strategy
- Use `git diff` guided manual revert for touched lines/files.
- No destructive git commands.

## Gate
- Requires explicit user `GO` for code changes outside `docs/codex/`.
