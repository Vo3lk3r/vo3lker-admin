# VO3LK3R System Architecture

## Purpose
VO3LK3R runs as a Windows-local autonomous AI workspace inside `C:\Users\volke\Vo3lk3r`.

The orchestrator core is the official system entry point for coordinated health, guard, registry, inventory, and runner execution.

Related navigation:

- `docs/INDEX.md`
  Main navigation page for architecture, operations, and supporting docs.
- `docs/WORKSPACE_MAP.md`
  Operator-facing folder, script, runner, and agent map.
- `docs/workspace_map.json`
  Machine-readable workspace index for tooling and structured lookup.

## Primary Flow
Every system run follows:

1. PLAN
2. GUARD
3. EXECUTE
4. VERIFY
5. LOG

## Canonical Entry Points
- `run_system.ps1`: orchestrator core entry point
- `tools\daily_run.ps1`: operational daily workflow
- `run_healthcheck_hardened.ps1`: observability baseline
- `run_observability.ps1`: consolidated observability sync
- `run_agent_registry.ps1`: canonical agent registry sync
- `run_command_bus.ps1`: queue and dispatch entry point for safe task requests
- `run_inventory.ps1`: inventory and section status
- `run_openai_migration_preflight.ps1`: model migration drift check

## Engine Mapping
- `ORCHESTRATOR CORE`: `01_CORE\orchestrator`
- `SAFETY ENGINE`: `tools\repo_guardian`, policy scripts, repo hooks
- `OBSERVABILITY ENGINE`: `tools\healthcheck`, inventory reports, doctor reports
- `STATE ENGINE`: `01_CORE\state_engine`
- `COMMAND BUS`: `01_CORE\command_bus`, `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\vo3lkr_runner\command_bus.py`
- `OBSERVABILITY ENGINE`: `01_CORE\observability`, `01_CORE\monitoring`
- `AGENT REGISTRY`: `01_CORE\agent_registry`
- `AUTOPILOT ENGINE`: `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1`
- `CONTENT FACTORY`: `01_CORE\content_factory`
- `ECONOMY ENGINE`: `01_CORE\economy_engine`, related business modules

## Output Model
- Inventory and orchestrator reports write to `04_OUTPUT\output\...` when available.
- Fallback is `output\...`.
- System-level orchestrator reports live under `system_reports\run_<UTCSTAMP>\`.

## State Model
The orchestrator core updates:

- `01_CORE\state_engine\data\system_state.json`
- `01_CORE\state_engine\data\last_runs.json`
- `01_CORE\state_engine\data\module_status.json`

These files are the lightweight SSOT for current system status until deeper engine integration is completed.

The state engine also reads the latest command bus snapshot when available:

- `01_CORE\command_bus\data\latest.json`

The orchestrator can run the command bus in three bounded modes:

- snapshot only
- enqueue one specific task
- dispatch one queued task
- enqueue and dispatch one specific task

The observability layer also maintains:

- `01_CORE\observability\data\current_observability.json`
- `01_CORE\observability\data\latest.json`
- `01_CORE\monitoring\system_status.json`
