# PHASE4_KPI_DASHBOARD_PLAN_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-4 P4-09 (`Phase-4 KPI-Dashboard fuer Ops etablieren`)

## Ziel

- Zentrale Ops-Sicht auf Phase-4-Governance-KPIs bereitstellen.
- KPI-Status aus vorhandener Evidence automatisiert aggregieren.

## KPI-Umfang (v1)

1. Flaky CI Trend (`flaky_ci_trend.jsonl`)
2. Recovery Drill Status (letzte `summary.json`)
3. Release Preflight Status
4. TRACEPARENT Audit Status
5. Shared-State Contract Status

## Automatisierung

- Generator:
  - `tools/phase4_ops_kpi_dashboard.py`
- Geplanter Workflow:
  - `.github/workflows/phase4-kpi-dashboard.yml` (wöchentlich + manuell)
- Standard-Artefakte:
  - `reports/phase4/kpi_dashboard_latest.json`
  - `reports/phase4/kpi_dashboard_latest.md`

## Betriebsregel

- Dashboard ist Monitoring- und Entscheidungsunterstützung, kein harter Merge-Blocker.
- `overall_status=partial` ist zulässig, wenn einzelne Datenquellen `unknown` sind.

## Evidence

- Snapshot:
  - `docs/runbooks/PHASE4_KPI_DASHBOARD_SNAPSHOT_2026-03-01.json`
  - `docs/runbooks/PHASE4_KPI_DASHBOARD_SNAPSHOT_2026-03-01.md`
