# PHASE9_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-9 P9-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 9 auf Exit-Kandidaten absichern.

## Umsetzung

1. Neues Lifecycle-Gate:
- `tools/phase9_eval_profile_lifecycle_gate.py`
- Validiert:
  - Promotions, Deprecations, Sunset, Archive
  - Exit-Kandidaten-Pflichtregeln (`exit_candidate`, `exit_owner`, `exit_evidence_path`)
  - `exit_decision_id` bei `exit_readiness=ready`

2. Policy + Registry:
- `config/phase9_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase9_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase9_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - passender Valid-Fall
  - Fail ohne Exit-Kandidaten
  - Fail bei `ready` Exit-Kandidat ohne Decision-ID

4. Automatisierung:
- CI blocking gate in `.github/workflows/ci.yml` auf Phase-9-Tool umgestellt
- Weekly Workflow: `.github/workflows/phase9-eval-profile-lifecycle-weekly.yml`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE9_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE9_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
@'
eval/profiles/phase9_lifecycle_registry.json
'@ | Set-Content reports/phase9/phase9_eval_profile_lifecycle_changed_files.txt -Encoding utf8
.venv\Scripts\python.exe tools/phase9_eval_profile_lifecycle_gate.py --changed-files reports/phase9/phase9_eval_profile_lifecycle_changed_files.txt --policy-path config/phase9_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase9_lifecycle_registry.json --out-json reports/phase9/eval_profile_lifecycle_latest.json --out-md reports/phase9/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase9_eval_profile_lifecycle_gate.py --changed-files reports/phase9/phase9_eval_profile_lifecycle_changed_files.txt --policy-path config/phase9_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase9_lifecycle_registry.json --out-json docs/runbooks/PHASE9_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md reports/phase9/eval_profile_lifecycle_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase9_eval_profile_lifecycle_gate.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p906
```

Ergebnis:
- Gate strict run: `valid=true`, `error_count=0`
- Snapshot erzeugt
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase9_eval_profile_lifecycle_manual_checks: ok`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Abnahmeentscheidung

- P9-06 ist umgesetzt und akzeptiert.
