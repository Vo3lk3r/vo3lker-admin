# PHASE8_RISK_REGISTER_AUTOMATION_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-8 P8-04

## Ziel

- Risiko-Register-Automation fuer Phase 8 mit Triage-Regeln und Aging-Alerts bereitstellen.

## Signale

1. `risk_table_parsing`: Risiko-Tabelle ist formal auswertbar.
2. `triage_consistency`: Prioritaets-Mapping passt zu Impact/Eintritt.
3. `aging_alerts`: Overdue/Due-Soon/Missing-Date Alerts sind vorhanden.

## Artefakte

- Tool:
  - `tools/phase8_risk_register_automation.py`
- Tests:
  - `tests/test_phase8_risk_register_automation.py`
- Workflow:
  - `.github/workflows/phase8-risk-register-automation-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE8_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase8/risk_register_automation_latest.json`
  - `reports/phase8/risk_register_automation_latest.md`

## Ergebnis (aktueller Stand)

- `overall_status=pass`
- `triage_mismatch_count=0`
- `critical_count=0`
- `strict_fail=false`
