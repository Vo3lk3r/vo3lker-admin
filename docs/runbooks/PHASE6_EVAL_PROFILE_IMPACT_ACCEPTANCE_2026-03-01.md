# PHASE6_EVAL_PROFILE_IMPACT_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-6 P6-05

## Ziel

- Eval-Profil-Versionierung verbindlich machen und Change-Impact-Analyse als CI-Gate integrieren.

## Umsetzung

1. Neues Governance-Tool:
- `tools/phase6_eval_profile_impact_gate.py`
- Kernfunktionen:
  - erkennt geaenderte Eval-Profile (`eval/profiles/*.json`)
  - prueft Versionssuffix im Profilnamen (`_v<integer>`)
  - vergleicht gegen Base-Ref (`git show <base_ref>:<path>`)
  - erzwingt in `--strict` bei inhaltlicher Aenderung einen Versions-Bump
  - erzeugt Impact-Report (Evaluator-Adds/Removes, `required_status`-Delta)

2. Testabdeckung:
- `tests/test_phase6_eval_profile_impact_gate.py`
- Verifiziert:
  - PASS bei korrektem Versions-Bump
  - FAIL bei inhaltlicher Aenderung ohne Versions-Bump
  - PASS wenn keine Profil-Aenderung vorliegt

3. CI-Integration (blockierend):
- `.github/workflows/ci.yml`
- Neuer Job: `Eval Profile Impact Gate (blocking)`
- Der Job:
  - bestimmt geaenderte Dateien je Event-Typ
  - bestimmt passenden Base-Ref
  - fuehrt `phase6_eval_profile_impact_gate.py --strict` aus
  - archiviert Report-Artefakte

4. Reproduzierbare Evidenz:
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_CHANGED_FILES_2026-03-01.txt`
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.json`
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase6_eval_profile_impact_gate.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p605_run2
git diff --name-only origin/main...HEAD > docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_CHANGED_FILES_2026-03-01.txt
.venv\Scripts\python.exe tools/phase6_eval_profile_impact_gate.py --changed-files docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_CHANGED_FILES_2026-03-01.txt --base-ref origin/main --out-json docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.json --out-md docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.md --strict
```

Ergebnis:
- Teststatus: `3 passed`
- Gate-Report: `valid=true`

## Evidenz

- `tools/phase6_eval_profile_impact_gate.py`
- `tests/test_phase6_eval_profile_impact_gate.py`
- `.github/workflows/ci.yml`
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_CHANGED_FILES_2026-03-01.txt`
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.json`
- `docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.md`

## Abnahmeentscheidung

- P6-05 ist umgesetzt und akzeptiert.
