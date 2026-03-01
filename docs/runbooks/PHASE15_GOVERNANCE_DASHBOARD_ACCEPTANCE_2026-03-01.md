# PHASE15_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-15 P15-03

## Ziel

- Governance-Dashboard um Phase-15-Signale und Trendvergleich gegen Phase-14-Baseline erweitern.

## Umsetzung

1. Neues Dashboard-Tool:
- `tools/phase15_governance_dashboard.py`
- Aggregiert Signale aus:
  - `docs/runbooks/PHASE14_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE15_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE15_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE14_MIDTERM_READINESS_REVIEW_2026-03-01.json`
- Liefert:
  - `overall_status`
  - `phase14_reference` + `phase15` Rollup
  - Phase-15 Signalstatus inkl. Quellen und Details

2. Testabdeckung:
- `tests/test_phase15_governance_dashboard.py`
- Verifiziert:
  - Dashboard-Erzeugung mit Phase-15-Signalen
  - `--strict`-Fehlerfall bei negativer KPI-Delta-Lage

3. Automatisierung:
- Weekly Workflow: `.github/workflows/phase15-governance-dashboard-weekly.yml`
- Erzeugt `reports/phase15/governance_dashboard_latest.{json,md}`
- Artefakt-Upload + Commit auf `main` (falls Aenderung vorhanden)

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase15_governance_dashboard.py --repo-root . --out-json reports/phase15/governance_dashboard_latest.json --out-md reports/phase15/governance_dashboard_latest.md --strict
.venv\Scripts\python.exe tools/phase15_governance_dashboard.py --repo-root . --out-json docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json --out-md docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.md
.venv\Scripts\python.exe -m pytest -q tests/test_phase15_governance_dashboard.py
```

Ergebnis:
- Dashboard strict run: `strict_fail=false`
- Snapshot erzeugt: `overall_status=partial`
- Teststatus: `2 passed`

## Evidenz

- `tools/phase15_governance_dashboard.py`
- `tests/test_phase15_governance_dashboard.py`
- `.github/workflows/phase15-governance-dashboard-weekly.yml`
- `reports/phase15/governance_dashboard_latest.json`
- `reports/phase15/governance_dashboard_latest.md`
- `docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_2026-03-01.md`

## Abnahmeentscheidung

- P15-03 ist umgesetzt und akzeptiert.


