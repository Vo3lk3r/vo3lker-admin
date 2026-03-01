# PHASE10_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-10 P10-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-10-SLO-Ziele nachziehen.

## Signalquellen

- Agent-Budget-Snapshot:
  - `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- Trend-Alerts:
  - `docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`
- Burnrate-Policy + Owner-Mapping:
  - `config/phase10_cross_agent_slo_policy.json`

## Phase-10 Kalibrierung

- Strengere Warn-Schwellen gegenueber Phase 9:
  - `duration_utilization_warn`: `0.8` (war `0.85`)
  - `retry_utilization_warn`: `0.7` (war `0.75`)
  - `burn_rate_warn`: `0.8` (war `0.85`)
- Kritisch-Schwellen bleiben auf Phase-9-Niveau:
  - `duration_utilization_critical`: `1.05`
  - `retry_utilization_critical`: `1.1`
  - `burn_rate_critical`: `1.1`

## Artefakte

- Tool:
  - `tools/phase10_cross_agent_slo_burnrate_tracking.py`
- Policy:
  - `config/phase10_cross_agent_slo_policy.json`
- Tests:
  - `tests/test_phase10_cross_agent_slo_burnrate_tracking.py`
- Workflow:
  - `.github/workflows/phase10-cross-agent-slo-burnrate-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE10_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase10/cross_agent_slo_burnrate_latest.json`
  - `reports/phase10/cross_agent_slo_burnrate_latest.md`

## Ergebnis (aktueller Stand)

- `status=warn`
- `critical_count=0`
- `warn_count=2`
- `error_count=0`
