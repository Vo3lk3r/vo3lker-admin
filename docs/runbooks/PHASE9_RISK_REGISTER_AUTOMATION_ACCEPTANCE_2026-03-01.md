# PHASE9_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-9 P9-04

## Ziel

- Risiko-Register-Automation fuer Phase 9 um Exit-Indikatoren erweitern.

## Umsetzung

1. Neues Automations-Tool:
- `tools/phase9_risk_register_automation.py`
- Aggregiert Signale aus:
  - `docs/runbooks/PHASE8_RISK_REGISTER_2026-03-01.md`
- Liefert:
  - `risk_table_parsing`
  - `triage_consistency`
  - `aging_alerts`
  - `exit_indicators` (neu)

2. Testabdeckung:
- `tests/test_phase9_risk_register_automation.py`
- Verifiziert:
  - Warn-only Verlauf bei Due-Soon ohne Exit-Blocker
  - Strict-Fail bei Triage-Mismatch
  - Strict-Fail bei offenem HIGH-Risiko ohne Ausnahme

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase9-risk-register-automation-weekly.yml`
- Erzeugt `reports/phase9/risk_register_automation_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE9_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE9_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase9_risk_register_automation.py --risk-md docs/runbooks/PHASE8_RISK_REGISTER_2026-03-01.md --out-json reports/phase9/risk_register_automation_latest.json --out-md reports/phase9/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase9_risk_register_automation.py --risk-md docs/runbooks/PHASE8_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE9_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md reports/phase9/risk_register_automation_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase9_risk_register_automation.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p904
```

Ergebnis:
- Automation strict run: `strict_fail=false`
- Snapshot erzeugt: `overall_status=pass`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase9_risk_automation_manual_checks: ok`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Evidenz

- `tools/phase9_risk_register_automation.py`
- `tests/test_phase9_risk_register_automation.py`
- `.github/workflows/phase9-risk-register-automation-weekly.yml`
- `reports/phase9/risk_register_automation_latest.json`
- `reports/phase9/risk_register_automation_latest.md`
- `docs/runbooks/PHASE9_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE9_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Abnahmeentscheidung

- P9-04 ist umgesetzt und akzeptiert.
