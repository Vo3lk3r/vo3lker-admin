# PHASE7_EVAL_PROFILE_LIFECYCLE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-7 P7-06

## Ziel

- Eval-Profil-Lifecycle (Promotion/Deprecation) mit verbindlichem Policy-Gate absichern.

## Policy-Regeln

- Profil-Aenderungen erfordern Registry-Update (`lifecycle_registry.json`).
- Promotions brauchen gueltige `decision_id` und Zielzustand `stable`.
- Deprecations brauchen `replacement`, gueltige `decision_id` und gueltiges `sunset_date` innerhalb der Policy-Fenster.
- Zulaessige States in `active_profiles`: `experimental`, `stable`, `deprecated`.

## Artefakte

- Tool:
  - `tools/phase7_eval_profile_lifecycle_gate.py`
- Policy:
  - `config/eval_profile_lifecycle_policy.json`
- Registry:
  - `eval/profiles/lifecycle_registry.json`
- Tests:
  - `tests/test_phase7_eval_profile_lifecycle_gate.py`
- CI Gate:
  - `.github/workflows/ci.yml` (`Eval Profile Lifecycle Gate (blocking)`)
- Weekly Workflow:
  - `.github/workflows/phase7-eval-profile-lifecycle-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase7/eval_profile_lifecycle_latest.json`
  - `reports/phase7/eval_profile_lifecycle_latest.md`

## Ergebnis (aktueller Stand)

- `valid=true`
- `error_count=0`
- `warn_count=0`
