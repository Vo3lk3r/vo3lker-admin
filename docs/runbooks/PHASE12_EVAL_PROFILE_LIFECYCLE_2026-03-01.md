# PHASE12_EVAL_PROFILE_LIFECYCLE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-12 P12-06

## Ziel

- Eval-Profil-Lifecycle-Gate fuer Phase 12 auf Exit-Kandidaten absichern.

## Policy-Schwerpunkte (Phase 12)

1. Registry-Update ist Pflicht bei Profil-Aenderungen.
2. Promotion/Deprecation/Archive-Eintraege erfordern gueltige Decision-IDs.
3. Sunset-/Archive-Fenster werden gegen Policy-Grenzen validiert.
4. Mindestens ein `exit_candidate` ist erforderlich.
5. `exit_candidate` braucht Owner + Evidence-Pfad.
6. `exit_readiness=ready` erfordert gueltige `exit_decision_id`.

## Artefakte

- Tool:
  - `tools/phase12_eval_profile_lifecycle_gate.py`
- Policy:
  - `config/phase12_eval_profile_lifecycle_policy.json`
- Registry:
  - `eval/profiles/phase12_lifecycle_registry.json`
- Tests:
  - `tests/test_phase12_eval_profile_lifecycle_gate.py`
- CI Integration (blocking):
  - `.github/workflows/ci.yml` (`Validate eval profile lifecycle policy for phase12 exit candidates (must pass)`)
- Weekly Workflow:
  - `.github/workflows/phase12-eval-profile-lifecycle-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE12_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase12/eval_profile_lifecycle_latest.json`
  - `reports/phase12/eval_profile_lifecycle_latest.md`

## Ergebnis (aktueller Stand)

- `valid=true`
- `error_count=0`
- `warn_count=0`
- Exit-Candidates in Registry vorhanden und policy-konform.

