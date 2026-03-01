# PHASE8_CROSS_AGENT_SLO_BURNRATE_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-8 P8-07

## Ziel

- Cross-Agent-SLO-Tracking in Phase 8 um explizite Burnrate-Signale erweitern.

## Signalquellen

- Agent-Budget-Snapshot:
  - `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- Trend-Alerts:
  - `docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`
- Burnrate-Policy + Owner-Mapping:
  - `config/phase8_cross_agent_slo_policy.json`

## Burnrate-Logik

- Pro Agent:
  - `duration_utilization` und `retry_utilization` gegen Warn/Kritisch-Schwellen
  - Trend-Level (`ok|warn|critical`) aus Trend-Alert
  - Burnrate-Signal als `max(utilization_proxy, trend_proxy)`
    - `utilization_proxy = max(duration_utilization, retry_utilization)`
    - `trend_proxy`: `warn=0.95`, `critical=1.15`, sonst `0.0`
  - Burnrate-Level aus `burn_rate_warn`/`burn_rate_critical`
- Routing:
  - `warn` -> `primary_channel`
  - `critical` -> `escalation_channel`
- Fehlende Owner-Mappings werden als `error` gewertet.

## Artefakte

- Tool:
  - `tools/phase8_cross_agent_slo_burnrate_tracking.py`
- Policy:
  - `config/phase8_cross_agent_slo_policy.json`
- Tests:
  - `tests/test_phase8_cross_agent_slo_burnrate_tracking.py`
- Workflow:
  - `.github/workflows/phase8-cross-agent-slo-burnrate-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE8_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase8/cross_agent_slo_burnrate_latest.json`
  - `reports/phase8/cross_agent_slo_burnrate_latest.md`

## Ergebnis (aktueller Stand)

- `status=warn`
- `critical_count=0`
- `warn_count=1`
- `error_count=0`
