# phase14_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-14 P14-07

## Ziel

- Cross-Agent-SLO-Burnrate auf Phase-14-SLO-Ziele nachziehen.

## Signalquellen

- Agent-Budget-Snapshot:
  - `docs/runbooks/PHASE14_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- Trend-Alerts:
  - `docs/runbooks/PHASE14_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`
- Burnrate-Policy + Owner-Mapping:
  - `config/phase14_cross_agent_slo_policy.json`

## Phase-14 Kalibrierung

- Warn-Schwellen weiter gesenkt:
  - `duration_utilization_warn`: `0.68`
  - `retry_utilization_warn`: `0.58`
  - `burn_rate_warn`: `0.68`
- Kritisch bleibt auf `duration_utilization_critical=1.02`, `retry_utilization_critical=1.05`, `burn_rate_critical=1.05`

## Artefakte

- Tool:
  - `tools/phase14_cross_agent_slo_burnrate_tracking.py`
- Policy:
  - `config/phase14_cross_agent_slo_policy.json`
- Tests:
  - `tests/test_phase14_cross_agent_slo_burnrate_tracking.py`
- Workflow:
  - `.github/workflows/phase14-cross-agent-slo-burnrate-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE14_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase14/cross_agent_slo_burnrate_latest.json`
  - `reports/phase14/cross_agent_slo_burnrate_latest.md`

## Ergebnis (aktueller Stand)

- `status=warn`
- `critical_count=0`
- `warn_count=2`
- `error_count=0`
