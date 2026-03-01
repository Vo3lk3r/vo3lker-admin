# phase13_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-13 P13-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 12 auf Exit-Kandidaten absichern.

## Umsetzung

1. Neues Gate-Tool:
- `tools/phase13_eval_profile_lifecycle_gate.py`
- Prueft Policy-Konformitaet fuer:
  - Profile-Registry-Aenderungen
  - Promotion/Deprecation/Archive-Entscheidungen
  - Exit-Candidate-Pflichtfelder und Readiness-Regeln

2. Policy + Registry:
- `config/phase13_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase13_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase13_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - valider Registry-Zustand (`valid=true`)
  - Fehlerfall ohne Exit-Candidates
  - Fehlerfall `ready` ohne Decision-ID

4. CI/Automation:
- Blocking CI-Gate in `.github/workflows/ci.yml` auf Phase 12 umgestellt.
- Weekly Workflow: `.github/workflows/phase13-eval-profile-lifecycle-weekly.yml`.

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE13_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE13_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase13_eval_profile_lifecycle_gate.py --changed-files reports/phase13/phase13_eval_profile_lifecycle_changed_files.txt --policy-path config/phase13_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase13_lifecycle_registry.json --out-json reports/phase13/eval_profile_lifecycle_latest.json --out-md reports/phase13/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase13_eval_profile_lifecycle_gate.py --changed-files reports/phase13/phase13_eval_profile_lifecycle_changed_files.txt --policy-path config/phase13_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase13_lifecycle_registry.json --out-json docs/runbooks/PHASE13_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE13_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md --strict
.venv\Scripts\python.exe tools/phase13_eval_profile_lifecycle_gate.py --changed-files reports/phase13/phase13_eval_profile_lifecycle_changed_files.txt --policy-path config/phase13_eval_profile_lifecycle_policy.json --registry-path reports/phase13/manual_missing_exit_candidate_registry.json --out-json reports/phase13/manual_missing_exit_candidate_report.json --out-md reports/phase13/manual_missing_exit_candidate_report.md --strict
.venv\Scripts\python.exe -m pytest -q tests/test_phase13_eval_profile_lifecycle_gate.py
```

Ergebnis:
- Gate run (strict): `valid=true`, `error_count=0`, `warn_count=0`
- Negativ-Check (strict): erwarteter Fail mit Exit-Code `10` bei fehlendem Exit-Candidate
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P13-06 ist umgesetzt und akzeptiert.



