# PHASE11_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-11 P11-03

## Ziel

- Governance-Dashboard um Phase-11-Signale erweitern und Trendvergleich gegen Phase-10-Baseline abbilden.

## Signale (Phase 11)

1. `entry_gate`: Referenz auf Phase-11 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-11 KPI-Targets.
3. `kpi_delta_vs_phase10`: Striktheitsvergleich der KPI-Targets gegen Phase 10.
4. `phase10_reference_dashboard`: Referenzstatus des Phase-10 Dashboards.
5. `phase10_midterm_reference`: Midterm-Readiness-Referenz aus Phase 10.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE11_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase11/governance_dashboard_latest.json`
  - `reports/phase11/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase11-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase11.status=partial`
- `kpi_delta_vs_phase10.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-11-Signale)

## Referenzen

- `tools/phase11_governance_dashboard.py`
- `tests/test_phase11_governance_dashboard.py`
- `docs/runbooks/PHASE10_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE10_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE11_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
