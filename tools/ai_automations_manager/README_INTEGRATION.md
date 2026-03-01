# AI Automations Manager - Pilot Integration

Status: wired into `vo3lkr.ps1`
Date: 2026-02-25

## Run Once
```powershell
pwsh ./vo3lkr.ps1 automations-manager-once
```

## Core Commands
```powershell
pwsh ./vo3lkr.ps1 automations-manager:status
pwsh ./vo3lkr.ps1 automations-manager:status-admin
pwsh ./vo3lkr.ps1 automations-manager:status-json
pwsh ./vo3lkr.ps1 automations-manager:status-prometheus
pwsh ./vo3lkr.ps1 automations-manager:snapshot
pwsh ./vo3lkr.ps1 automations-manager:gate
pwsh ./vo3lkr.ps1 automations-manager:doctor
pwsh ./vo3lkr.ps1 automations-manager:run-now
pwsh ./vo3lkr.ps1 automations-manager:pause
pwsh ./vo3lkr.ps1 automations-manager:resume
pwsh ./vo3lkr.ps1 automations-manager:uninstall
```

## Install Modes
```powershell
pwsh ./vo3lkr.ps1 automations-manager:install-safe
pwsh ./vo3lkr.ps1 automations-manager:install-active
```

## One-Command Flows
```powershell
pwsh ./vo3lkr.ps1 automations-manager:up-safe
pwsh ./vo3lkr.ps1 automations-manager:up-active
pwsh ./vo3lkr.ps1 automations-manager:down
```

## Notes
- `SAFE` mode enforces `-AutopilotOff` in scheduler task arguments.
- `ACTIVE` mode runs configured jobs.
- `status-admin` prints task enabled/state/mode and recent logs.
- `status-json` writes `output/AUTOMATIONS_MANAGER_STATUS.json`.
- `status-prometheus` writes `output/AUTOMATIONS_MANAGER_STATUS.prom`.
- `snapshot` runs json + prometheus + gate in one command.
- `gate` writes `output/AUTOMATIONS_MANAGER_GATE.json` and exits with code `2` on failed health gate.
- Gate staleness threshold can be tuned via `VO3LKR_AUTOMATIONS_GATE_MAX_STALE_SECONDS` (default `1200`, minimum `60`).
- Global `pwsh ./vo3lkr.ps1 doctor` includes the automations-manager doctor as an integrated check.
- Plugin `http_probe.get_json` is available for local service health checks.
- Prepared task `starter_broker_health_local` exists in `config/automations.yaml` (default disabled).
