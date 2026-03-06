# VO3LK3R Control Plane

## Purpose

Phase 1 defines the minimum control plane needed to run VO3LK3R as a traceable local system:

- `Agent Registry` is the canonical inventory of available agents and runner roles.
- `State Engine` is the lightweight SSOT for current runtime status.
- `Command Bus` is the queue and dispatch surface for safe task execution requests.

This keeps planning, execution state, and dispatch separated but connected through machine-readable artifacts.

## Canonical Files

### Agent Registry

- `01_CORE\agent_registry\data\current_registry.json`
- `01_CORE\agent_registry\data\registry_summary.json`
- `01_CORE\agent_registry\data\latest.json`

### State Engine

- `01_CORE\state_engine\data\current_state.json`
- `01_CORE\state_engine\data\system_state.json`
- `01_CORE\state_engine\data\module_status.json`
- `01_CORE\state_engine\data\latest.json`

### Command Bus

- `config\system\command_bus.yaml`
- `01_CORE\command_bus\data\current_queue.json`
- `01_CORE\command_bus\data\command_history.jsonl`
- `01_CORE\command_bus\data\latest.json`

## Command Bus Lifecycle

1. `enqueue`
   A task YAML inside the workspace is registered as a queue entry with request metadata.
2. `dispatch-next`
   The oldest queued request is moved to `running` and executed through the existing runner pack.
3. `state sync`
   The state engine reads the latest command bus snapshot and exposes queue depth and active request pointers.
4. `log`
   Every enqueue and dispatch transition is appended to `command_history.jsonl`.

## Entry Points

- `pwsh -File .\run_agent_registry.ps1`
- `pwsh -File .\run_state_engine.ps1`
- `pwsh -File .\run_command_bus.ps1 -Command enqueue -Task <task.yaml>`
- `pwsh -File .\run_command_bus.ps1 -Command enqueue-dispatch -Task <task.yaml>`
- `pwsh -File .\run_command_bus.ps1 -Command dispatch-next`
- `pwsh -File .\run_system.ps1 -CommandBusDispatch`
- `pwsh -File .\run_system.ps1 -CommandBusTask <task.yaml> -CommandBusMode B`
- `pwsh -File .\run_system.ps1 -CommandBusTask <task.yaml> -CommandBusEnqueueDispatch`

## Operator Guide

For the step-by-step operator workflow, use:

- `docs\operations\control_plane_runbook.md`

## Safety Model

- Task files must stay inside `C:\Users\volke\Vo3lk3r`.
- Command bus dispatch uses the existing runner guard and policy enforcement.
- Network stays disabled unless the runner policy explicitly allows it.
- Destructive steps still require approval through the runner guard.

## Expected Outcome

After Phase 1, VO3LK3R can answer:

- which agents exist
- what the current system state is
- whether a task is queued or running
- what the last dispatch result was

## Orchestrator Integration

`run_system.ps1` now treats the command bus as a first-class control-plane step.

- Default behavior: refresh command bus snapshot
- `-CommandBusTask <task.yaml>`: enqueue one task during the run
- `-CommandBusDispatch`: dispatch exactly one queued task during the run
- `-CommandBusTask <task.yaml> -CommandBusEnqueueDispatch`: enqueue and dispatch one task in one bounded run

This keeps each orchestrator cycle bounded and auditable.
