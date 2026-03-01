# PHASE7_CROSS_AGENT_SLO_TRACKING_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-7 P7-07

## Ziel

- Cross-Agent-SLO-Tracking mit expliziter Owner-Zuordnung und Eskalationspfaden operationalisieren.

## Signalquellen

- Agent-Budget-Snapshot:
  - `docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json`
- Trend-Alerts:
  - `docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json`
- Policy + Owner-Mapping:
  - `config/phase7_cross_agent_slo_policy.json`

## Eskalationslogik

- Pro Agent:
  - `duration_utilization` + `retry_utilization` gegen Warn/Kritisch-Schwellen
  - Trend-Level (`ok|warn|critical`) aus Trend-Alert
  - Gesamtlevel (`ok|warn|critical`) aus kombiniertem Signal
- Routing:
  - `warn` -> `primary_channel`
  - `critical` -> `escalation_channel`
- Fehlende Owner-Mappings werden als `error` gewertet.

## Artefakte

- Tool:
  - `tools/phase7_cross_agent_slo_tracking.py`
- Policy:
  - `config/phase7_cross_agent_slo_policy.json`
- Tests:
  - `tests/test_phase7_cross_agent_slo_tracking.py`
- Workflow:
  - `.github/workflows/phase7-cross-agent-slo-weekly.yml`
- Snapshot:
  - `docs/runbooks/PHASE7_CROSS_AGENT_SLO_SNAPSHOT_2026-03-01.json`
- Latest Reports:
  - `reports/phase7/cross_agent_slo_latest.json`
  - `reports/phase7/cross_agent_slo_latest.md`

## Ergebnis (aktueller Stand)

- `status=warn`
- `critical_count=0`
- `warn_count=1`
- `error_count=0`
