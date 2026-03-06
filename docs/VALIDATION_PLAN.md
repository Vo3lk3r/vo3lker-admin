# Validation Plan

This document defines a practical two-week validation plan for the current VO3LK3R monitoring, health, guard, and command-bus runtime state.

## Goals

- Validate the dashboard lifecycle on a normal Windows host outside Codex CLI.
- Verify the isolated Control-Center runtime and pinned dependency stack.
- Confirm healthcheck, repo guard, runner self-test, command bus, and observability behavior.
- Separate code defects from host-specific or sandbox-specific runtime effects.

## Week 1

### 1. Start dashboard on a normal host

Command:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\start_dashboard.ps1
```

Expected:

- Exit code `0`
- [server.pid](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\server.pid) exists
- [port.txt](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\port.txt) exists
- [control_center_runtime.log](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\control_center_runtime.log) contains `app_startup`

### 2. Verify dashboard HTTP endpoints

Commands:

```powershell
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
(Invoke-WebRequest "http://127.0.0.1:$port/api/status").StatusCode
(Invoke-WebRequest "http://127.0.0.1:$port/dashboard.html").StatusCode
```

Expected:

- both responses return `200`

### 3. Run a 10-minute dashboard stability check

Command:

```powershell
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
1..20 | ForEach-Object { Start-Sleep -Seconds 30; try { (Invoke-WebRequest "http://127.0.0.1:$port/api/status" -TimeoutSec 3).StatusCode } catch { $_.Exception.Message } }
```

Expected:

- only `200` responses

Artifacts:

- [server.log](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\server.log)
- [server.err.log](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\server.err.log)

### 4. Stop dashboard cleanly

Command:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\stop_dashboard.ps1
```

Expected:

- no listener remains on the dashboard port
- `server.pid` and `port.txt` are removed
- [server.log](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\logs\server.log) contains `runtime_pid_candidate` or `process_stopped`

### 5. Verify maintenance window behavior

Commands:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\stop_dashboard.ps1
pwsh -File .\01_CORE\monitoring\scripts\ensure_dashboard.ps1
Get-Content .\01_CORE\monitoring\logs\self_heal.log -Tail 20
```

Expected:

- log contains `maintenance_active ... action=skip`

### 6. Bootstrap the isolated runtime

Command:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\bootstrap_control_center_runtime.ps1
```

Expected:

- runtime bootstrap completes successfully

Artifacts:

- `01_CORE\monitoring\.runtime\control_center\`

### 7. Verify pinned package consistency

Command:

```powershell
C:\Users\volke\Vo3lk3r\01_CORE\monitoring\.runtime\control_center\.venv\Scripts\python.exe -c "import importlib.metadata as m; print(m.version('fastapi')); print(m.version('pydantic')); import pydantic_core; print(pydantic_core.__version__); print(m.version('uvicorn'))"
```

Expected:

- `fastapi 0.135.1`
- `pydantic 2.12.5`
- `pydantic_core 2.41.5`
- `uvicorn 0.41.0`

### 8. Run workspace healthcheck

Command:

```powershell
powershell -File .\run_healthcheck_hardened.ps1
```

Expected:

- full run completes without script crash

Artifact:

- `output\task_logs\healthcheck\healthcheck_YYYYMMDD_HHMMSS`

### 9. Run repo guardian preflight

Command:

```powershell
pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight
```

Expected:

- no runtime failure

Artifact:

- [out](/abs/path/C:\Users\volke\Vo3lk3r\tools\repo_guardian\out)

### 10. Run runner self-test

Command:

```powershell
pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1
```

Expected:

- `OK`

## Week 2

### 1. Run command-bus smoke test

Commands:

```powershell
pwsh -File .\run_command_bus.ps1 -Command snapshot
pwsh -File .\run_command_bus.ps1 -Command enqueue
pwsh -File .\run_command_bus.ps1 -Command dispatch-next
pwsh -File .\run_command_bus_hygiene.ps1 -DryRun
```

Expected:

- no crash in any step

### 2. Run orchestrator dry run

Command:

```powershell
pwsh -File .\run_system.ps1
```

Expected:

- state and observability artifacts remain internally consistent

### 3. Refresh observability

Command:

```powershell
pwsh -File .\run_observability.ps1
```

Expected:

- [latest.json](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\observability\data\latest.json) points to the newest report

### 4. Verify dashboard status in observability

Commands:

```powershell
$latest = Get-Content .\01_CORE\observability\data\latest.json -Raw | ConvertFrom-Json
Get-Content $latest.latest_report
```

Expected:

- dashboard state in the report matches the real live state

### 4a. Verify control-plane API exposure of `agent_kernel`

Commands:

```powershell
pwsh -File .\run_control_matrix_telemetry.ps1
pwsh -File .\01_CORE\control_matrix\verify_control_plane_endpoints.ps1 -MatrixBaseUrl http://127.0.0.1:<CONTROL_MATRIX_PORT>
```

Or, if only the dashboard endpoint is available at first:

```powershell
pwsh -File .\01_CORE\control_matrix\verify_control_plane_endpoints.ps1
```

Expected:

- `dashboard.api_ok = true`
- `dashboard.has_agent_kernel = true`
- when `-MatrixBaseUrl` is provided:
  - `control_matrix.api_ok = true`
  - `control_matrix.has_agent_kernel = true`

Default operator path:

- `.\run_control_matrix_telemetry.ps1`
- `.\run_control_matrix_telemetry.cmd`
- `.\status_control_matrix_telemetry.ps1`
- `.\stop_control_matrix_telemetry.ps1`

Default telemetry endpoint:

- `http://127.0.0.1:8788/api/system/observability`

### 5. Run a 1-hour dashboard stability check

Command:

```powershell
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
1..60 | ForEach-Object { Start-Sleep -Seconds 60; try { (Invoke-WebRequest "http://127.0.0.1:$port/api/status" -TimeoutSec 3).StatusCode } catch { $_.Exception.Message } }
```

Expected:

- dashboard remains stable on a normal host

### 6. Re-check CLI sandbox caveat

Review:

- [README.md](/abs/path/C:\Users\volke\Vo3lk3r\README.md)
- [README.md](/abs/path/C:\Users\volke\Vo3lk3r\01_CORE\monitoring\README.md)

Expected:

- documentation clearly distinguishes normal-host validation from Codex-CLI/job-scoped behavior

### 7. Re-test recovery and self-heal against controlled stop

Commands:

```powershell
pwsh -File .\01_CORE\monitoring\scripts\stop_dashboard.ps1
pwsh -File .\01_CORE\monitoring\scripts\ensure_dashboard.ps1
```

Expected:

- no immediate restart during maintenance window

### 8. Create a PR test protocol

Required fields:

- command
- exit code
- result summary
- artifact path
- residual risk

### 9. Classify open findings

Use these categories:

- `Code`
- `Host`
- `Policy`

### 10. Prepare a release decision

Outcome should classify the monitoring/operator path as one of:

- `ready`
- `ready with host caveat`
- `not ready`

## Validation Evidence Template

For each executed command, capture:

- exact command
- date and host type
- exit code
- short result summary
- artifact path
- whether the result is authoritative on a normal host or only indicative inside Codex CLI
