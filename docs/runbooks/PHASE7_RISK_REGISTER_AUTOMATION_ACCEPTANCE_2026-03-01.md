# PHASE7_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-7 P7-04

## Ziel

- Risiko-Register-Automation mit reproduzierbaren Triage- und Aging-Regeln bereitstellen und in Weekly-Governance integrieren.

## Umsetzung

1. Neues Tool:
- `tools/phase7_risk_register_automation.py`
- Liest Risk-Register-Markdown:
  - `docs/runbooks/PHASE6_RISK_REGISTER_2026-03-01.md`
- Bewertet:
  - `risk_table_parsing`
  - `triage_consistency`
  - `aging_alerts`
- Liefert:
  - `overall_status`
  - normalisierte Risikozeilen
  - Mismatch- und Alert-Details

2. Testabdeckung:
- `tests/test_phase7_risk_register_automation.py`
- Verifiziert:
  - pass/partial-Szenario mit `due_soon` Warnung
  - strict-fail bei Triage-Mismatch
  - strict-fail bei `HIGH`-Overdue (`critical`)

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase7-risk-register-automation-weekly.yml`
- Erzeugt `reports/phase7/risk_register_automation_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase7_risk_register_automation.py --risk-md docs/runbooks/PHASE6_RISK_REGISTER_2026-03-01.md --out-json reports/phase7/risk_register_automation_latest.json --out-md reports/phase7/risk_register_automation_latest.md --strict
.venv\Scripts\python.exe tools/phase7_risk_register_automation.py --risk-md docs/runbooks/PHASE6_RISK_REGISTER_2026-03-01.md --out-json docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json --out-md reports/phase7/risk_register_automation_latest.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase7_risk_register_automation.py --basetemp tmp_pytest_p704_local
```

Ergebnis:
- Strict run: `strict_fail=false`
- Snapshot: `overall_status=pass`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase7_risk_register_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase7_risk_register_automation.py`
- `tests/test_phase7_risk_register_automation.py`
- `.github/workflows/phase7-risk-register-automation-weekly.yml`
- `reports/phase7/risk_register_automation_latest.json`
- `reports/phase7/risk_register_automation_latest.md`
- `docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_RISK_REGISTER_AUTOMATION_2026-03-01.md`

## Abnahmeentscheidung

- P7-04 ist umgesetzt und akzeptiert.
