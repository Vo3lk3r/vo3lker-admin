# PHASE8_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-04

## Ziel

- Risiko-Register-Automation mit Triage-Regeln und Aging-Alerts fuer Phase 8 integrieren.

## Umsetzung

1. Neues Tool:
- `tools/phase8_risk_register_automation.py`
- Funktionen:
  - Parsing der Risiko-Tabelle
  - Priority-Triage-Konsistenz (`impact + likelihood -> priority`)
  - Aging-Alerts (`due_soon`, `overdue`, `missing_target_date`)
  - strict fail bei `fail|unknown` Signalen

2. Testabdeckung:
- `tests/test_phase8_risk_register_automation.py`
- Verifiziert:
  - PASS/PARTIAL bei Due-Soon-Warnlage
  - strict FAIL bei Triage-Mismatch
  - strict FAIL bei overdue HIGH

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase8-risk-register-automation-weekly.yml`
- Erzeugt:
  - `reports/phase8/risk_register_automation_latest.json`
  - `reports/phase8/risk_register_automation_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase8_risk_register_automation.py --risk-md docs/runbooks/PHASE7_RISK_REGISTER_2026-03-01.md --out-json reports/phase8/risk_register_automation_latest.json --out-md reports/phase8/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase8_risk_register_automation.py --risk-md docs/runbooks/PHASE7_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE8_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md reports/phase8/risk_register_automation_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_risk_register_automation.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p804
```

Ergebnis:
- Strict run: `overall_status=pass`, `strict_fail=false`
- Snapshot erzeugt: `overall_status=pass`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_risk_register_automation_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Abnahmeentscheidung

- P8-04 ist umgesetzt und akzeptiert.
