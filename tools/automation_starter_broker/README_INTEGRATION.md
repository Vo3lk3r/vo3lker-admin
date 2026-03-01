# Automation Starter Broker - Repo Integration

Status: imported and wired to `tools/ai_automations_manager`
Date: 2026-02-25

## Start Broker (Local)
```powershell
pwsh ./tools/automation_starter_broker/scripts/start_broker.ps1
```

## Broker Control via vo3lkr.ps1
```powershell
pwsh ./vo3lkr.ps1 automations-manager:broker-start
pwsh ./vo3lkr.ps1 automations-manager:broker-stop
pwsh ./vo3lkr.ps1 automations-manager:broker-status
pwsh ./vo3lkr.ps1 automations-manager:broker-status-prometheus
pwsh ./vo3lkr.ps1 automations-manager:broker-smoke
```

## Manual Health Check
```powershell
pwsh ./tools/automation_starter_broker/scripts/healthcheck_broker.ps1
```

## Automations Manager Wiring
The manager config now contains two broker tasks:
- `starter_broker_ensure_running` (self-heal, starts broker if endpoint is down)
- `starter_broker_health_local` (health probe)

Location:
- `tools/ai_automations_manager/config/automations.yaml`

Current default:
- both tasks `enabled: true`
- order: `ensure_running` first, then `health_local`

To validate manually:
1. Run manager once:
```powershell
pwsh ./vo3lkr.ps1 automations-manager-once
```
2. Check latest run logs in:
`tools/ai_automations_manager/logs/runs/`

## Snapshot Artifacts
`automations-manager:snapshot` now writes:
- `output/AUTOMATIONS_MANAGER_STATUS.json`
- `output/AUTOMATIONS_MANAGER_STATUS.prom`
- `output/AUTOMATIONS_MANAGER_BROKER_STATUS.json`
- `output/AUTOMATIONS_MANAGER_BROKER_STATUS.prom`
- `output/AUTOMATIONS_MANAGER_GATE.json`

## Doctor Integration
`pwsh ./vo3lkr.ps1 doctor` includes:
- `broker_status` (warn-only, lightweight)
- `broker_smoke` optional via `VO3LKR_DOCTOR_BROKER_SMOKE=1`

## Plugin Added
`tools/ai_automations_manager/src/automation_manager/main.py` now supports:
- `http_probe.get_json`
- `process_guard.ensure_http_service`

`process_guard.ensure_http_service` probes `http://127.0.0.1:8787/health` and starts
`scripts/start_broker.ps1` if needed.
