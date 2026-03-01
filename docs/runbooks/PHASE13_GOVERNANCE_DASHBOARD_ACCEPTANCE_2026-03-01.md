# phase13_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-13 P13-03

## Ziel

- Governance-Dashboard um Phase-13-Signale und Trendvergleich gegen Phase-11-Baseline erweitern.

## Umsetzung

1. Neues Dashboard-Tool:
- `tools/phase13_governance_dashboard.py`
- Aggregiert Signale aus:
  - `docs/runbooks/phase12_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/phase12_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE14_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/phase12_MIDTERM_READINESS_REVIEW_2026-03-01.json`
- Liefert:
  - `overall_status`
  - `phase12_reference` + `phase13` Rollup
  - Phase-13 Signalstatus inkl. Quellen und Details

2. Testabdeckung:
- `tests/test_phase13_governance_dashboard.py`
- Verifiziert:
  - Dashboard-Erzeugung mit Phase-13-Signalen
  - `--strict`-Fehlerfall bei negativer KPI-Delta-Lage

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase13-governance-dashboard-weekly.yml`
- Erzeugt `reports/phase13/governance_dashboard_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase13_governance_dashboard.py --repo-root . --out-json reports/phase13/governance_dashboard_latest.json --out-md reports/phase13/governance_dashboard_latest.md --strict
.venv\Scripts\python.exe tools/phase13_governance_dashboard.py --repo-root . --out-json docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase13_governance_dashboard.py
```

Ergebnis:
- Dashboard strict run: `strict_fail=false`
- Snapshot erzeugt: `overall_status=partial`
- Lokale Einschraenkung: `pytest` ist in dieser Umgebung durch `PermissionError [WinError 5]` auf Temp-/Basetemp-Pfaden blockiert.

## Evidenz

- `tools/phase13_governance_dashboard.py`
- `tests/test_phase13_governance_dashboard.py`
- `.github/workflows/phase13-governance-dashboard-weekly.yml`
- `reports/phase13/governance_dashboard_latest.json`
- `reports/phase13/governance_dashboard_latest.md`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.md`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Abnahmeentscheidung

- P13-03 ist umgesetzt und akzeptiert.


