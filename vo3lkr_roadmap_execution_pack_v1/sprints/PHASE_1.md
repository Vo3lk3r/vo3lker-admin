# Phase 1 — Quick Wins (1–2 weeks)

## Deliverables
1) Hash caching
2) Deterministic parallel compliance snapshots
3) Central config adoption
4) Data Integrity Evaluator wired into CI

## Notes (risk)
- Parallelism must not break determinism. Keep stable ordering.
- Hash cache must be invalidated correctly (mtime+size+path).
