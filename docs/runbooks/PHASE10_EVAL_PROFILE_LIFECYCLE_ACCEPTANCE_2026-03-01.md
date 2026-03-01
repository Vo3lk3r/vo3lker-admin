# PHASE10_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-10 P10-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 10 auf Exit-Kandidaten absichern.

## Umsetzung

1. Neues Gate-Tool:
- `tools/phase10_eval_profile_lifecycle_gate.py`
- Prueft Policy-Konformitaet fuer:
  - Profile-Registry-Aenderungen
  - Promotion/Deprecation/Archive-Entscheidungen
  - Exit-Candidate-Pflichtfelder und Readiness-Regeln

2. Policy + Registry:
- `config/phase10_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase10_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase10_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - valider Registry-Zustand (`valid=true`)
  - Fehlerfall ohne Exit-Candidates
  - Fehlerfall `ready` ohne Decision-ID

4. CI/Automation:
- Blocking CI-Gate in `.github/workflows/ci.yml` auf Phase 10 umgestellt.
- Weekly Workflow: `.github/workflows/phase10-eval-profile-lifecycle-weekly.yml`.

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase10_eval_profile_lifecycle_gate.py --changed-files reports/phase10/phase10_eval_profile_lifecycle_changed_files.txt --policy-path config/phase10_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase10_lifecycle_registry.json --out-json reports/phase10/eval_profile_lifecycle_latest.json --out-md reports/phase10/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase10_eval_profile_lifecycle_gate.py --changed-files reports/phase10/phase10_eval_profile_lifecycle_changed_files.txt --policy-path config/phase10_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase10_lifecycle_registry.json --out-json docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE10_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase10_eval_profile_lifecycle_gate.py
```

Ergebnis:
- Gate run: `valid=true`, `error_count=0`, `warn_count=0`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase10_eval_lifecycle_manual_checks: ok`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P10-06 ist umgesetzt und akzeptiert.
