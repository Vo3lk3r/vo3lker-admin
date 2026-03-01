# PHASE7_GOVERNANCE_DASHBOARD_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-7 P7-03

## Ziel

- Governance-Dashboard um Phase-7-Signale erweitern und Trendvergleich gegen Phase-6-Baseline abbilden.

## Signale (Phase 7)

1. `entry_gate`: Referenz auf Phase-7 Entry-Gate Snapshot.
2. `kpi_targets_approved`: Freigabezustand der Phase-7 KPI-Targets.
3. `kpi_delta_vs_phase6`: Striktheitsvergleich der KPI-Targets gegen Phase 6.
4. `phase6_reference_dashboard`: Referenzstatus des konsolidierten Phase-6 Dashboards.
5. `performance_trend_alert_reference`: Trend-Alert-Status aus Phase 6.

## Artefakte

- Dashboard Snapshot:
  - `docs/runbooks/PHASE7_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- Operational Latest:
  - `reports/phase7/governance_dashboard_latest.json`
  - `reports/phase7/governance_dashboard_latest.md`
- Workflow:
  - `.github/workflows/phase7-governance-dashboard-weekly.yml`

## Ergebnis (aktueller Stand)

- `overall_status=partial`
- `phase7.status=partial`
- `kpi_delta_vs_phase6.status=pass`
- `--strict` aktuell `pass` (kein `fail|unknown` innerhalb der Phase-7-Signale)

## Referenzen

- `tools/phase7_governance_dashboard.py`
- `tests/test_phase7_governance_dashboard.py`
- `docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE7_ENTRY_GATE_SNAPSHOT_2026-03-01.json`
