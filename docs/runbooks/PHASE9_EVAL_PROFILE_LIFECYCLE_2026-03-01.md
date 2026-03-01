# PHASE9_EVAL_PROFILE_LIFECYCLE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-9 P9-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 9 auf Exit-Kandidaten absichern.

## Lifecycle-Regeln (Phase 9)

- Registry-/Policy-Validierung fuer Promotions, Deprecations, Sunset, Archive.
- Exit-Kandidaten muessen explizit als `exit_candidate=true` markiert sein.
- Exit-Kandidaten brauchen `exit_owner` und `exit_evidence_path`.
- Exit-Kandidaten mit `exit_readiness=ready` benoetigen `exit_decision_id`.

## Artefakte

- Tool:
  - `tools/phase9_eval_profile_lifecycle_gate.py`
- Policy:
  - `config/phase9_eval_profile_lifecycle_policy.json`
- Registry:
  - `eval/profiles/phase9_lifecycle_registry.json`
- Tests:
  - `tests/test_phase9_eval_profile_lifecycle_gate.py`
- Workflows:
  - `.github/workflows/ci.yml` (blocking gate)
  - `.github/workflows/phase9-eval-profile-lifecycle-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE9_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase9/eval_profile_lifecycle_latest.json`
  - `reports/phase9/eval_profile_lifecycle_latest.md`

## Ergebnis (aktueller Stand)

- `valid=true`
- `error_count=0`
- `warn_count=0`
- `exit_candidates_count=2`
