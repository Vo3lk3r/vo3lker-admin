# PHASE7_RISK_REGISTER_AUTOMATION_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-7 P7-04

## Ziel

- Risiko-Register-Automation mit Triage-Regeln und Aging-Alerts in Phase 7 integrieren.

## Triage-Regeln

- Prioritaetsableitung aus `Impact` + `Eintritt`:
  - Score 6 (`High+High`) -> `HIGH`
  - Score 4-5 -> `MED`
  - Score 2-3 -> `LOW`
- Abweichungen zwischen abgeleiteter und eingetragener Prioritaet werden als Triage-Mismatch markiert.

## Aging-Alert-Regeln

- Nur fuer `Open`-Risiken.
- `overdue`:
  - `HIGH` -> `critical`
  - `MED/LOW` -> `warn`
- `due_soon`:
  - `HIGH` <= 3 Tage
  - `MED` <= 7 Tage
  - `LOW` <= 14 Tage

## Artefakte

- Tool:
  - `tools/phase7_risk_register_automation.py`
- Tests:
  - `tests/test_phase7_risk_register_automation.py`
- Weekly Workflow:
  - `.github/workflows/phase7-risk-register-automation-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase7/risk_register_automation_latest.json`
  - `reports/phase7/risk_register_automation_latest.md`

## Ergebnis (aktueller Stand)

- `overall_status=pass`
- `mismatch_count=0`
- `aging_warn_count=0`
- `aging_critical_count=0`
