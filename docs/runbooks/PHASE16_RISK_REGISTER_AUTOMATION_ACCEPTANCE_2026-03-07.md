# PHASE16_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-07.md

Status: ACCEPTED  
Datum: 2026-03-07  
Kriterium: Phase-16 P16-04

## Ziel

- Risiko-Register-Automation um Phase-16-Exit-Indikatoren erweitern.

## Umsetzung

1. Neues Automation-Tool:
- `tools/phase16_risk_register_automation.py`
- Bewertet:
  - Risk-Table Parsing
  - Triage-Konsistenz (Impact + Eintritt -> Prioritaet)
  - Aging Alerts (due soon/overdue)
  - Exit-Indikatoren (Open HIGH ohne Ausnahme, Owner-Luecken, fehlende Zieltermine)

2. Testabdeckung:
- `tests/test_phase16_risk_register_automation.py`
- Verifiziert:
  - pass+warn Szenario
  - strict fail bei Triage-Mismatch
  - strict fail bei Open-HIGH ohne Ausnahme

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase16-risk-register-automation-weekly.yml`
- Erzeugt `reports/phase16/risk_register_automation_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase16_risk_register_automation.py --risk-md docs/runbooks/PHASE16_RISK_REGISTER_2026-03-01.md --out-json reports/phase16/risk_register_automation_latest.json --out-md reports/phase16/risk_register_automation_latest.md
.venv\Scripts\python.exe tools/phase16_risk_register_automation.py --risk-md docs/runbooks/PHASE16_RISK_REGISTER_2026-03-01.md --out-json reports/phase16/risk_register_automation_latest.json --out-md reports/phase16/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase16_risk_register_automation.py --risk-md docs/runbooks/PHASE16_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase16_risk_register_automation.py
```

Ergebnis:
- non-strict run: `overall_status=pass`
- strict run: `strict_fail=false`
- Teststatus: `3 passed`

## Evidenz

- `tools/phase16_risk_register_automation.py`
- `tests/test_phase16_risk_register_automation.py`
- `.github/workflows/phase16-risk-register-automation-weekly.yml`
- `reports/phase16/risk_register_automation_latest.json`
- `reports/phase16/risk_register_automation_latest.md`
- `docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Abnahmeentscheidung

- P16-04 ist umgesetzt und akzeptiert.

