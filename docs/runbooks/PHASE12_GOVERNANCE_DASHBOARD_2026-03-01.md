# PHASE12_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-12 P12-03

## Ziel

- Governance-Dashboard um Phase-12-Signale erweitern und Trendvergleich gegen Phase-11-Baseline abbilden.

## Signale (Phase 12)

1. `entry_gate`: Referenz auf Phase-12 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-12 KPI-Targets.
3. `kpi_delta_vs_phase11`: Striktheitsvergleich der KPI-Targets gegen Phase 11.
4. `phase11_reference_dashboard`: Referenzstatus des Phase-11 Dashboards.
5. `phase11_midterm_reference`: Midterm-Readiness-Referenz aus Phase 11.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE12_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase12/governance_dashboard_latest.json`
  - `reports/phase12/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase12-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase12.status=partial`
- `kpi_delta_vs_phase11.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-12-Signale)

## Referenzen

- `tools/phase12_governance_dashboard.py`
- `tests/test_phase12_governance_dashboard.py`
- `docs/runbooks/PHASE11_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE11_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE12_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE12_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
