# PHASE16_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-07.md

Status: ACCEPTED  
Datum: 2026-03-07  
Kriterium: Phase-16 P16-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 16 auf Exit-Kandidaten absichern.

## Umsetzung

1. Lifecycle Gate:
- `tools/phase16_eval_profile_lifecycle_gate.py`
- validiert:
  - Registry-Konsistenz bei Profil-Aenderungen
  - Promotions/Deprecations/Archives mit Decision-ID-Checks
  - Exit-Candidate-Regeln (`state`, `readiness`, `owner`, `evidence`, `exit_decision_id`)

2. Policy + Registry:
- `config/phase16_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase16_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase16_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - pass auf valide Registry
  - strict fail ohne Exit-Candidates
  - strict fail bei ready Exit-Candidate ohne Decision-ID

4. Automatisierung:
- Weekly Workflow: `.github/workflows/phase16-eval-profile-lifecycle-weekly.yml`
- Erzeugt `reports/phase16/eval_profile_lifecycle_latest.{json,md}`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase16_eval_profile_lifecycle_gate.py --changed-files reports/phase16/phase16_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase16_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase16_lifecycle_registry.json --out-json reports/phase16/eval_profile_lifecycle_latest.json --out-md reports/phase16/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase16_eval_profile_lifecycle_gate.py --changed-files reports/phase16/phase16_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase16_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase16_lifecycle_registry.json --out-json docs/runbooks/PHASE16_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE16_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase16_eval_profile_lifecycle_gate.py
```

Ergebnis:
- strict run: `valid=true`
- snapshot run: `valid=true`
- teststatus: `3 passed`

## Abnahmeentscheidung

- P16-06 ist umgesetzt und akzeptiert.
