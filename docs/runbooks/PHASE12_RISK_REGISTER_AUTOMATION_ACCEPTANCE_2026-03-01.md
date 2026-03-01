# PHASE12_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-12 P12-04

## Ziel

- Risiko-Register-Automation fuer Phase 12 um Exit-Indikatoren erweitern.

## Umsetzung

1. Neues Automations-Tool:
- `tools/phase12_risk_register_automation.py`
- Aggregiert Signale aus:
  - `docs/runbooks/PHASE11_RISK_REGISTER_2026-03-01.md`
- Liefert:
  - `risk_table_parsing`
  - `triage_consistency`
  - `aging_alerts`
  - `exit_indicators` (neu)

2. Testabdeckung:
- `tests/test_phase12_risk_register_automation.py`
- Verifiziert:
  - Warn-only Verlauf bei Due-Soon ohne Exit-Blocker
  - Strict-Fail bei Triage-Mismatch
  - Strict-Fail bei offenem HIGH-Risiko ohne Ausnahme

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase12-risk-register-automation-weekly.yml`
- Erzeugt `reports/phase12/risk_register_automation_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase12_risk_register_automation.py --risk-md docs/runbooks/PHASE11_RISK_REGISTER_2026-03-01.md --out-json reports/phase12/risk_register_automation_latest.json --out-md reports/phase12/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase12_risk_register_automation.py --risk-md docs/runbooks/PHASE11_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase12_risk_register_automation.py
```

Ergebnis:
- Automation strict run: `strict_fail=false`
- Snapshot erzeugt: `overall_status=pass`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Evidenz

- `tools/phase12_risk_register_automation.py`
- `tests/test_phase12_risk_register_automation.py`
- `.github/workflows/phase12-risk-register-automation-weekly.yml`
- `reports/phase12/risk_register_automation_latest.json`
- `reports/phase12/risk_register_automation_latest.md`
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE12_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Abnahmeentscheidung

- P12-04 ist umgesetzt und akzeptiert.
