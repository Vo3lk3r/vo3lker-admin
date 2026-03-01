# PHASE7_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-7 P7-06

## Ziel

- Eval-Profil-Lifecycle fuer Promotions/Deprecations durch Policy-Gate und CI-Blocker formal absichern.

## Umsetzung

1. Lifecycle-Gate Tool:
- `tools/phase7_eval_profile_lifecycle_gate.py`
- Prueft:
  - Registry-Update-Pflicht bei Profilaenderungen
  - Promotion-Policy (`to=stable`, `decision_id`)
  - Deprecation-Policy (`replacement`, `sunset_date` Fenster, `decision_id`)
  - zulaessige `active_profiles.state` Werte

2. Policy + Registry:
- `config/eval_profile_lifecycle_policy.json`
- `eval/profiles/lifecycle_registry.json`

3. Testabdeckung:
- `tests/test_phase7_eval_profile_lifecycle_gate.py`
- Verifiziert:
  - pass bei ausgerichteter Profil-/Registry-Aenderung
  - fail bei Profilaenderung ohne Registry-Update
  - fail bei Deprecation ausserhalb Sunset-Policy-Fenster

4. CI/Governance Integration:
- Blockierender CI-Job in `.github/workflows/ci.yml`:
  - `Eval Profile Lifecycle Gate (blocking)`
- Weekly-Automation:
  - `.github/workflows/phase7-eval-profile-lifecycle-weekly.yml`

5. Snapshot-Evidenz:
- `docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase7_eval_profile_lifecycle_gate.py --changed-files reports/phase7/eval_profile_lifecycle_changed_files.txt --policy-path config/eval_profile_lifecycle_policy.json --registry-path eval/profiles/lifecycle_registry.json --out-json reports/phase7/eval_profile_lifecycle_latest.json --out-md reports/phase7/eval_profile_lifecycle_latest.md --strict
.venv\Scripts\python.exe tools/phase7_eval_profile_lifecycle_gate.py --changed-files reports/phase7/eval_profile_lifecycle_changed_files.txt --policy-path config/eval_profile_lifecycle_policy.json --registry-path eval/profiles/lifecycle_registry.json --out-json docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json --out-md reports/phase7/eval_profile_lifecycle_latest.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase7_eval_profile_lifecycle_gate.py --basetemp tmp_pytest_p706_local
```

Ergebnis:
- Gate run: `valid=true`, `error_count=0`, `warn_count=0`
- Snapshot erzeugt: `valid=true`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase7_eval_profile_lifecycle_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase7_eval_profile_lifecycle_gate.py`
- `config/eval_profile_lifecycle_policy.json`
- `eval/profiles/lifecycle_registry.json`
- `tests/test_phase7_eval_profile_lifecycle_gate.py`
- `.github/workflows/ci.yml`
- `.github/workflows/phase7-eval-profile-lifecycle-weekly.yml`
- `reports/phase7/eval_profile_lifecycle_latest.json`
- `reports/phase7/eval_profile_lifecycle_latest.md`
- `docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_EVAL_PROFILE_LIFECYCLE_2026-03-01.md`

## Abnahmeentscheidung

- P7-06 ist umgesetzt und akzeptiert.
