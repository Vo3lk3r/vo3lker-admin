# PHASE16_RISK_REGISTER_AUTOMATION_2026-03-07.md

Status: ACTIVE  
Datum: 2026-03-07  
Scope: Phase-16 P16-04

## Ziel

- Risiko-Register-Automation um Phase-16-Exit-Indikatoren erweitern.
- Triage-Konsistenz, Aging-Alerts und Exit-Signale reproduzierbar auswerten.

## Signale (Phase 16)

1. `risk_table_parsing`: Tabelle aus Risk-Register ist parsebar.
2. `triage_consistency`: Prioritaet passt zu Impact/Eintritt.
3. `aging_alerts`: Due-soon/Overdue-Signale fuer offene Risiken.
4. `exit_indicators`: Open-HIGH ohne Ausnahme, Owner-Luecken und fehlende Zieltermine.

## Artefakte

- Tool:
  - `tools/phase16_risk_register_automation.py`
- Tests:
  - `tests/test_phase16_risk_register_automation.py`
- Workflow:
  - `.github/workflows/phase16-risk-register-automation-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase16/risk_register_automation_latest.json`
  - `reports/phase16/risk_register_automation_latest.md`

## Ergebnis (aktueller Stand)

- `overall_status=pass`
- `triage_consistency.status=pass`
- `aging_alerts.status=pass`
- `exit_indicators.status=pass`
- `--strict` aktuell `pass` (keine `fail|unknown`-Signale)

