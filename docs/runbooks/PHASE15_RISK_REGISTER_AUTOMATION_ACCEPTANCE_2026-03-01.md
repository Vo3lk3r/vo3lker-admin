# PHASE15_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-15 P15-04

## Ziel

- Risiko-Register-Automation um Phase-15-Exit-Indikatoren erweitern.

## Umsetzung

1. Neues Automation-Tool:
- `tools/phase15_risk_register_automation.py`
- Bewertet:
  - Risk-Table Parsing
  - Triage-Konsistenz (Impact + Eintritt -> Prioritaet)
  - Aging Alerts (due soon/overdue)
  - Exit-Indikatoren (Open HIGH ohne Ausnahme, Owner-Luecken, fehlende Zieltermine)

2. Testabdeckung:
- `tests/test_phase15_risk_register_automation.py`
- Verifiziert:
  - pass+warn Szenario
  - strict fail bei Triage-Mismatch
  - strict fail bei Open-HIGH ohne Ausnahme

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase15-risk-register-automation-weekly.yml`
- Erzeugt `reports/phase15/risk_register_automation_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase15_risk_register_automation.py --risk-md docs/runbooks/PHASE14_RISK_REGISTER_2026-03-01.md --out-json reports/phase15/risk_register_automation_latest.json --out-md reports/phase15/risk_register_automation_latest.md
.venv\Scripts\python.exe tools/phase15_risk_register_automation.py --risk-md docs/runbooks/PHASE14_RISK_REGISTER_2026-03-01.md --out-json reports/phase15/risk_register_automation_latest.json --out-md reports/phase15/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase15_risk_register_automation.py --risk-md docs/runbooks/PHASE14_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase15_risk_register_automation.py
```

Ergebnis:
- non-strict run: `overall_status=pass`
- strict run: `strict_fail=false`
- Teststatus: `3 passed`

## Evidenz

- `tools/phase15_risk_register_automation.py`
- `tests/test_phase15_risk_register_automation.py`
- `.github/workflows/phase15-risk-register-automation-weekly.yml`
- `reports/phase15/risk_register_automation_latest.json`
- `reports/phase15/risk_register_automation_latest.md`
- `docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Abnahmeentscheidung

- P15-04 ist umgesetzt und akzeptiert.

