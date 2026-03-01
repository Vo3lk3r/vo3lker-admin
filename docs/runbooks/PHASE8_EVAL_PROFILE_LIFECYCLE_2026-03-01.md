# PHASE8_EVAL_PROFILE_LIFECYCLE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-8 P8-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 8 mit verbindlichen Sunset/Archive-Regeln bereitstellen.

## Signale

1. `policy_conformance`: Promotions/Deprecations/Archives sind policy-konform.
2. `sunset_window_enforced`: Deprecation-Sunset liegt im erlaubten Fenster.
3. `archive_grace_enforced`: Archive erfolgt nicht vor Sunset und nicht nach Grace-Window.
4. `decision_traceability`: Neue Lifecycle-Events besitzen gueltige `decision_id`.

## Artefakte

- Tool:
  - `tools/phase8_eval_profile_lifecycle_gate.py`
- Policy/Registry:
  - `config/phase8_eval_profile_lifecycle_policy.json`
  - `eval/profiles/phase8_lifecycle_registry.json`
- Tests:
  - `tests/test_phase8_eval_profile_lifecycle_gate.py`
- Workflows:
  - `.github/workflows/ci.yml` (blocking Gate)
  - `.github/workflows/phase8-eval-profile-lifecycle-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE8_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase8/eval_profile_lifecycle_latest.json`
  - `reports/phase8/eval_profile_lifecycle_latest.md`

## Ergebnis (aktueller Stand)

- `valid=true`
- `error_count=0`
- `warn_count=0`
