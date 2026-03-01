# PHASE8_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-03

## Ziel

- Governance-Dashboard um Phase-8-Signale und Trendvergleich gegen Phase-7-Baseline erweitern.

## Umsetzung

1. Neues Dashboard-Tool:
- `tools/phase8_governance_dashboard.py`
- Aggregiert Signale aus:
  - `docs/runbooks/PHASE7_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE7_MIDTERM_READINESS_REVIEW_2026-03-01.json`
- Liefert:
  - `overall_status`
  - `phase7_reference` + `phase8` Rollup
  - Phase-8 Signalstatus inkl. Quellen und Details

2. Testabdeckung:
- `tests/test_phase8_governance_dashboard.py`
- Verifiziert:
  - Dashboard-Erzeugung mit Phase-8-Signalen
  - `--strict`-Fehlerfall bei negativer KPI-Delta-Lage

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase8-governance-dashboard-weekly.yml`
- Erzeugt `reports/phase8/governance_dashboard_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase8_governance_dashboard.py --repo-root . --out-json reports/phase8/governance_dashboard_latest.json --out-md reports/phase8/governance_dashboard_latest.md --strict
.venv\Scripts\python.exe tools/phase8_governance_dashboard.py --repo-root . --out-json docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json --out-md reports/phase8/governance_dashboard_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_governance_dashboard.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p803
```

Ergebnis:
- Dashboard strict run: `strict_fail=false`
- Snapshot erzeugt: `overall_status=partial`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_dashboard_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Evidenz

- `tools/phase8_governance_dashboard.py`
- `tests/test_phase8_governance_dashboard.py`
- `.github/workflows/phase8-governance-dashboard-weekly.yml`
- `reports/phase8/governance_dashboard_latest.json`
- `reports/phase8/governance_dashboard_latest.md`
- `docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Abnahmeentscheidung

- P8-03 ist umgesetzt und akzeptiert.
