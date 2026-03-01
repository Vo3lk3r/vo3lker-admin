# PHASE10_EVAL_PROFILE_LIFECYCLE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-10 P10-06

## Ziel

- Eval-Profil-Lifecycle-Gate fuer Phase 10 auf Exit-Kandidaten absichern.

## Policy-Schwerpunkte (Phase 10)

1. Registry-Update ist Pflicht bei Profil-Aenderungen.
2. Promotion/Deprecation/Archive-Eintraege erfordern gueltige Decision-IDs.
3. Sunset-/Archive-Fenster werden gegen Policy-Grenzen validiert.
4. Mindestens ein `exit_candidate` ist erforderlich.
5. `exit_candidate` braucht Owner + Evidence-Pfad.
6. `exit_readiness=ready` erfordert gueltige `exit_decision_id`.

## Artefakte

- Tool:
  - `tools/phase10_eval_profile_lifecycle_gate.py`
- Policy:
  - `config/phase10_eval_profile_lifecycle_policy.json`
- Registry:
  - `eval/profiles/phase10_lifecycle_registry.json`
- Tests:
  - `tests/test_phase10_eval_profile_lifecycle_gate.py`
- CI Integration (blocking):
  - `.github/workflows/ci.yml` (`Eval Profile Lifecycle Gate Phase10`)
- Weekly Workflow:
  - `.github/workflows/phase10-eval-profile-lifecycle-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase10/eval_profile_lifecycle_latest.json`
  - `reports/phase10/eval_profile_lifecycle_latest.md`

## Ergebnis (aktueller Stand)

- `valid=true`
- `error_count=0`
- `warn_count=0`
- Exit-Candidates in Registry vorhanden und policy-konform.
