# PHASE15_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-15 P15-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 15 auf Exit-Kandidaten absichern.

## Umsetzung

1. Lifecycle Gate:
- `tools/phase15_eval_profile_lifecycle_gate.py`
- validiert:
  - Registry-Konsistenz bei Profil-Aenderungen
  - Promotions/Deprecations/Archives mit Decision-ID-Checks
  - Exit-Candidate-Regeln (`state`, `readiness`, `owner`, `evidence`, `exit_decision_id`)

2. Policy + Registry:
- `config/phase15_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase15_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase15_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - pass auf valide Registry
  - strict fail ohne Exit-Candidates
  - strict fail bei ready Exit-Candidate ohne Decision-ID

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase15-eval-profile-lifecycle-weekly.yml`
- Erzeugt `reports/phase15/eval_profile_lifecycle_latest.{json,md}`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase15_eval_profile_lifecycle_gate.py --changed-files reports/phase15/phase15_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase15_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase15_lifecycle_registry.json --out-json reports/phase15/eval_profile_lifecycle_latest.json --out-md reports/phase15/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase15_eval_profile_lifecycle_gate.py --changed-files reports/phase15/phase15_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase15_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase15_lifecycle_registry.json --out-json docs/runbooks/PHASE15_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE15_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase15_eval_profile_lifecycle_gate.py
```

Ergebnis:
- strict run: `valid=true`
- snapshot run: `valid=true`
- teststatus: `3 passed`

## Abnahmeentscheidung

- P15-06 ist umgesetzt und akzeptiert.
