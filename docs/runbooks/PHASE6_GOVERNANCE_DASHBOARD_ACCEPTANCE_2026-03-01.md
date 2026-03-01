# PHASE6_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-6 P6-06

## Ziel

- End-to-End Governance-Signale aus Phase 4/5/6 in ein konsolidiertes Dashboard ueberfuehren.

## Umsetzung

1. Neues Dashboard-Tool:
- `tools/phase6_governance_dashboard.py`
- Aggregiert Signale aus:
  - Phase 4: `reports/phase4/kpi_dashboard_latest.json`
  - Phase 5: Eval-Passrate, Multicontainer-Trace, Chaos-Resilience, Agent-Performance-Budget, Readiness-Gate
  - Phase 6: KPI-Framework, Runtime-Resilience, Shared-State-v2-Check, Eval-Profile-Impact
- Liefert:
  - `overall_status`
  - rollup je Phase (`phase4`, `phase5`, `phase6`)
  - detaillierte Signal-Status + Source-Referenzen

2. Testabdeckung:
- `tests/test_phase6_governance_dashboard.py`
- Verifiziert:
  - `overall_status=partial` bei partiellem Phase-4-Rollup
  - `--strict` failt erwartbar bei fehlenden Eingangsartefakten

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase6-governance-dashboard-weekly.yml`
- Erzeugt `reports/phase6/governance_dashboard_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`

## Verifikation

Ausgefuehrt:

```powershell
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase6_governance_dashboard.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p606_run2
.venv\Scripts\python.exe tools/phase6_governance_dashboard.py --repo-root . --out-json reports/phase6/governance_dashboard_latest.json --out-md reports/phase6/governance_dashboard_latest.md
.venv\Scripts\python.exe tools/phase6_governance_dashboard.py --repo-root . --out-json docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json --out-md reports/phase6/governance_dashboard_latest.md
```

Ergebnis:
- Teststatus: `2 passed`
- Dashboard-Status: `overall_status=partial`

Hinweis:
- `partial` ist aktuell erwartbar, da im Phase-4-Input `overall_status=partial` vorliegt (u. a. wegen `flaky_ci=unknown` im letzten Snapshot).

## Evidenz

- `tools/phase6_governance_dashboard.py`
- `tests/test_phase6_governance_dashboard.py`
- `.github/workflows/phase6-governance-dashboard-weekly.yml`
- `reports/phase6/governance_dashboard_latest.json`
- `reports/phase6/governance_dashboard_latest.md`
- `docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`

## Abnahmeentscheidung

- P6-06 ist umgesetzt und akzeptiert.
