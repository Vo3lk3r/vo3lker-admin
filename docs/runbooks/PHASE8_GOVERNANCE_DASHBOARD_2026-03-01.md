# PHASE8_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-8 P8-03

## Ziel

- Governance-Dashboard um Phase-8-Signale erweitern und Trendvergleich gegen Phase-7-Baseline abbilden.

## Signale (Phase 8)

1. `entry_gate`: Referenz auf Phase-8 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-8 KPI-Targets.
3. `kpi_delta_vs_phase7`: Striktheitsvergleich der KPI-Targets gegen Phase 7.
4. `phase7_reference_dashboard`: Referenzstatus des Phase-7 Dashboards.
5. `phase7_midterm_reference`: Midterm-Readiness-Referenz aus Phase 7.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE8_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase8/governance_dashboard_latest.json`
  - `reports/phase8/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase8-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase8.status=partial`
- `kpi_delta_vs_phase7.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-8-Signale)

## Referenzen

- `tools/phase8_governance_dashboard.py`
- `tests/test_phase8_governance_dashboard.py`
- `docs/runbooks/PHASE7_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
