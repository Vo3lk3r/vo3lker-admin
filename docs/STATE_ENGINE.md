# VO3LK3R State Engine

## Purpose
The state engine is the lightweight SSOT for current VO3LK3R runtime status.

It consolidates orchestrator, module, and latest-run pointers into stable machine-readable state files.

## Canonical Files
- `01_CORE\state_engine\data\system_state.json`
- `01_CORE\state_engine\data\last_runs.json`
- `01_CORE\state_engine\data\module_status.json`
- `01_CORE\state_engine\data\current_state.json`
- `01_CORE\state_engine\data\state_history.jsonl`
- `01_CORE\state_engine\data\latest.json`

## Operational Entry Point
- `run_state_engine.ps1`

## Current Model
- `system_state.json`: current top-level engine status
- `last_runs.json`: last known run pointers
- `module_status.json`: current per-module status
- `current_state.json`: consolidated current state snapshot
- `state_history.jsonl`: append-only condensed history
- `latest.json`: pointers for consumers

## Control Plane Integration

The state engine also projects Phase 1 control-plane pointers when available:

- latest agent registry pointer
- latest command bus queue pointer
- command bus queue depth
- active command request ID
- command bus verification summary

## Compatibility Notes

The state engine can receive upstream module statuses that are compatibility-aware rather than strictly environment-perfect.

Examples:

- healthcheck-derived control-plane data may be sourced from native Windows fallbacks when CIM is blocked
- command-bus state may be present even when other optional modules are skipped

The state snapshot should therefore be read as operational truth, not as a guarantee that every underlying host capability was directly available.

## Expected Use
1. Run orchestrator core.
2. Sync state engine.
3. Read `current_state.json` or `latest.json` from dashboards and automation.
