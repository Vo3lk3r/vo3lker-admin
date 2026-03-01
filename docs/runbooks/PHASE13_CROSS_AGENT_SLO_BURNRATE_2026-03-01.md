# phase13_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-13 P13-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-13-SLO-Ziele nachziehen.

## Signalquellen

- Agent-Budget-Snapshot:
  - `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- Trend-Alerts:
  - `docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`
- Burnrate-Policy + Owner-Mapping:
  - `config/phase13_cross_agent_slo_policy.json`

## Phase-13 Kalibrierung

- Strengere Warn-Schwellen gegenueber Phase 11:
  - `duration_utilization_warn`: `0.70` (war `0.75`)
  - `retry_utilization_warn`: `0.60` (war `0.65`)
  - `burn_rate_warn`: `0.70` (war `0.75`)
- Kritisch-Schwellen bleiben auf Phase-11-Niveau:
  - `duration_utilization_critical`: `1.05`
  - `retry_utilization_critical`: `1.1`
  - `burn_rate_critical`: `1.1`

## Artefakte

- Tool:
  - `tools/phase13_cross_agent_slo_burnrate_tracking.py`
- Policy:
  - `config/phase13_cross_agent_slo_policy.json`
- Tests:
  - `tests/test_phase13_cross_agent_slo_burnrate_tracking.py`
- Workflow:
  - `.github/workflows/phase13-cross-agent-slo-burnrate-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE13_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase13/cross_agent_slo_burnrate_latest.json`
  - `reports/phase13/cross_agent_slo_burnrate_latest.md`

## Ergebnis (aktueller Stand)

- `status=warn`
- `critical_count=0`
- `warn_count=2`
- `error_count=0`




