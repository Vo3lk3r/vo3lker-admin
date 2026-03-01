# phase13_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-13 P13-03

## Ziel

- Governance-Dashboard um Phase-13-Signale erweitern und Trendvergleich gegen Phase-11-Baseline abbilden.

## Signale (Phase 12)

1. `entry_gate`: Referenz auf Phase-13 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-13 KPI-Targets.
3. `kpi_delta_vs_phase12`: Striktheitsvergleich der KPI-Targets gegen Phase 11.
4. `phase12_reference_dashboard`: Referenzstatus des Phase-11 Dashboards.
5. `phase12_midterm_reference`: Midterm-Readiness-Referenz aus Phase 11.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE13_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase13/governance_dashboard_latest.json`
  - `reports/phase13/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase13-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase13.status=partial`
- `kpi_delta_vs_phase12.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-13-Signale)

## Referenzen

- `tools/phase13_governance_dashboard.py`
- `tests/test_phase13_governance_dashboard.py`
- `docs/runbooks/phase12_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/phase12_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE14_ENTRY_GATE_SNAPSHOT_2026-03-01.json`


