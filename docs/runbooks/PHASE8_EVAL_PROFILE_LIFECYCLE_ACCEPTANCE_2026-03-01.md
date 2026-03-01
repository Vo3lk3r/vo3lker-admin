# PHASE8_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-06

## Ziel

- Eval-Lifecycle-Gate fuer Phase 8 um Sunset/Archive-Regeln erweitern.

## Umsetzung

1. Neues Lifecycle-Gate:
- `tools/phase8_eval_profile_lifecycle_gate.py`
- Merkmale:
  - Policy-validierung fuer Promotion/Deprecation/Archive
  - Sunset-Window-Check (`max_sunset_window_days`)
  - Archive-Grace-Check (`archive_grace_days`)
  - Decision-ID-Validierung fuer neue Lifecycle-Events
  - strict fail bei Policy-Verletzungen (`exit 10`)

2. Phase-8 Policy/Registry:
- `config/phase8_eval_profile_lifecycle_policy.json`
- `eval/profiles/phase8_lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase8_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - PASS bei gueltigem Registry-Stand
  - FAIL bei fehlender Archive-Decision-ID
  - FAIL bei ueberschrittener Sunset+Grace ohne Archive-Eintrag

4. Automatisierung:
- Blocking CI-Gate in `.github/workflows/ci.yml` auf Phase-8 Gate umgestellt.
- Weekly Workflow: `.github/workflows/phase8-eval-profile-lifecycle-weekly.yml`
- Erzeugt:
  - `reports/phase8/eval_profile_lifecycle_latest.json`
  - `reports/phase8/eval_profile_lifecycle_latest.md`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
@'
eval/profiles/phase8_lifecycle_registry.json
'@ | Set-Content reports/phase8/phase8_eval_profile_lifecycle_changed_files.txt -Encoding utf8
.venv\Scripts\python.exe tools/phase8_eval_profile_lifecycle_gate.py --changed-files reports/phase8/phase8_eval_profile_lifecycle_changed_files.txt --policy-path config/phase8_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase8_lifecycle_registry.json --out-json reports/phase8/eval_profile_lifecycle_latest.json --out-md reports/phase8/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase8_eval_profile_lifecycle_gate.py --changed-files reports/phase8/phase8_eval_profile_lifecycle_changed_files.txt --policy-path config/phase8_eval_profile_lifecycle_policy.json --registry-path eval/profiles/phase8_lifecycle_registry.json --out-json docs/runbooks/PHASE8_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md reports/phase8/eval_profile_lifecycle_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_eval_profile_lifecycle_gate.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p806
```

Ergebnis:
- Strict run: `valid=true`, `error_count=0`, `warn_count=0`
- Snapshot erzeugt: `valid=true`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_eval_profile_lifecycle_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish kann in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses scheitern.

## Abnahmeentscheidung

- P8-06 ist umgesetzt und akzeptiert.
