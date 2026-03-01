# PHASE15_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-15 P15-03

## Ziel

- Governance-Dashboard um Phase-15-Signale erweitern und Trendvergleich gegen Phase-14-Baseline abbilden.

## Signale (Phase 15)

1. `entry_gate`: Referenz auf Phase-15 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-15 KPI-Targets.
3. `kpi_delta_vs_phase14`: Striktheitsvergleich der KPI-Targets gegen Phase 14.
4. `phase14_reference_dashboard`: Referenzstatus des Phase-14 Dashboards.
5. `phase14_midterm_reference`: Midterm-Readiness-Referenz aus Phase 14.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase15/governance_dashboard_latest.json`
  - `reports/phase15/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase15-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase15.status=partial`
- `kpi_delta_vs_phase14.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-15-Signale)

## Referenzen

- `tools/phase15_governance_dashboard.py`
- `tests/test_phase15_governance_dashboard.py`
- `docs/runbooks/PHASE14_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE15_ENTRY_GATE_SNAPSHOT_2026-03-01.json`


