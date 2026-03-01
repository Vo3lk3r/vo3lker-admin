# phase14_RISK_REGISTER_AUTOMATION_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-14 P14-04

## Ziel

- Risiko-Register-Automation fuer Phase 13 um Exit-Indikatoren erweitern.

## Signale

1. `risk_table_parsing`: Risiko-Tabelle ist formal auswertbar.
2. `triage_consistency`: Prioritaets-Mapping passt zu Impact/Eintritt.
3. `aging_alerts`: Overdue/Due-Soon/Missing-Date Alerts sind vorhanden.
4. `exit_indicators`: Exit-nahe Risikosignale (offene HIGH ohne Ausnahme, fehlende Owner, Overdue/Missing Target).

## Exit-Indikatoren (Phase 13)

- `open_high_without_exception_count`: offene `HIGH`-Risiken ohne explizite Ausnahme (`[EXCEPTION_APPROVED]`).
- `owner_unassigned_open_count`: offene Risiken ohne belastbare Owner-Zuordnung.
- `overdue_open_count`: offene Risiken mit ueberschrittenem Zieltermin.
- `missing_target_open_count`: offene Risiken ohne gueltigen Zieltermin.

## Artefakte

- Tool:
  - `tools/phase14_risk_register_automation.py`
- Tests:
  - `tests/test_phase14_risk_register_automation.py`
- Workflow:
  - `.github/workflows/phase14-risk-register-automation-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE14_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase14/risk_register_automation_latest.json`
  - `reports/phase14/risk_register_automation_latest.md`

## Ergebnis (aktueller Stand)

- `overall_status=pass`
- `triage_mismatch_count=0`
- `critical_count=0`
- `open_high_without_exception_count=0`
- `strict_fail=false`



