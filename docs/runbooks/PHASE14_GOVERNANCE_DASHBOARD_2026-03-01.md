# phase14_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-14 P14-03

## Ziel

- Governance-Dashboard um Phase-14-Signale erweitern und Trendvergleich gegen Phase-13-Baseline abbilden.

## Signale (Phase 14)

1. `entry_gate`: Referenz auf Phase-14 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-14 KPI-Targets.
3. `kpi_delta_vs_phase13`: Striktheitsvergleich der KPI-Targets gegen Phase 13.
4. `phase13_reference_dashboard`: Referenzstatus des Phase-13 Dashboards.
5. `phase13_midterm_reference`: Midterm-Readiness-Referenz aus Phase 13.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE14_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase14/governance_dashboard_latest.json`
  - `reports/phase14/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase14-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase14.status=partial`
- `kpi_delta_vs_phase13.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-14-Signale)

## Referenzen

- `tools/phase14_governance_dashboard.py`
- `tests/test_phase14_governance_dashboard.py`
- `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_ENTRY_GATE_SNAPSHOT_2026-03-01.json`

