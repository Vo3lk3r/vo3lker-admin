# phase14_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-14 P14-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 13 auf Exit-Kandidaten absichern.

## Umsetzung

1. Neues Gate-Tool:
- `tools/phase14_eval_profile_lifecycle_gate.py`
- Prueft Policy-Konformitaet fuer:
  - Profile-Registry-Aenderungen
  - Promotion/Deprecation/Archive-Entscheidungen
  - Exit-Candidate-Pflichtfelder und Readiness-Regeln

2. Policy + Registry:
- `config/phase14_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase14_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase14_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - valider Registry-Zustand (`valid=true`)
  - Fehlerfall ohne Exit-Candidates
  - Fehlerfall `ready` ohne Decision-ID

4. CI/Automation:
- Blocking CI-Gate in `.github/workflows/ci.yml` auf Phase 14 ausgerichtet.
- Weekly Workflow: `.github/workflows/phase14-eval-profile-lifecycle-weekly.yml`.

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE14_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE14_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase14_eval_profile_lifecycle_gate.py --changed-files reports/phase14/phase14_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase14_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase14_lifecycle_registry.json --out-json reports/phase14/eval_profile_lifecycle_latest.json --out-md reports/phase14/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase14_eval_profile_lifecycle_gate.py --changed-files reports/phase14/phase14_eval_profile_lifecycle_changed_files.txt --base-ref HEAD~1 --policy-path config/phase14_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase14_lifecycle_registry.json --out-json docs/runbooks/PHASE14_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE14_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md --strict
.venv\Scripts\python.exe -m pytest -q tests/test_phase14_eval_profile_lifecycle_gate.py
```

Ergebnis:
- Gate run (strict): `valid=true`, `error_count=0`, `warn_count=0`
- Negativ-Check (strict): erwarteter Fail mit Exit-Code `10` bei fehlendem Exit-Candidate oder fehlender Decision-ID

## Abnahmeentscheidung

- P14-06 ist umgesetzt und akzeptiert.
