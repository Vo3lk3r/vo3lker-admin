# VO3LK3R Task Schema v2

## Purpose

Task schema v2 is the bridge between the current runner YAML tasks and the wider control-plane/orchestrator model.

It adds:

- stable task identity
- explicit risk declaration
- verifier intent
- log target hints
- safe-by-default classification

The runner remains backward-compatible with older minimal YAML tasks.

## Required v2 Fields

- `schema_version`
- `task_id`
- `name`
- `description`
- `requires_network`
- `risk_level`
- `requires_approval`
- `safe_by_default`
- `verification.mode`
- `log_targets`
- `steps`

Reference file:

- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\schema\task_v2.yaml`

## Safe-By-Default Tasks

Safe-by-default tasks should generally have:

- `risk_level: low`
- `requires_network: false`
- `requires_approval: false`
- steps limited to bounded workspace actions such as:
  - `mkdir`
  - `write_file`
  - `copy`
  - `move`

Typical examples:

- status snapshots
- report generation
- sandbox note writing
- local artifact preparation

## Approval-Gated Tasks

Approval-gated tasks should be treated as higher risk when they include:

- `delete`
- `run_cmd`
- `http_request`
- network access
- destructive file changes

Typical examples:

- deleting files
- external HTTP requests
- shell command execution

These tasks should normally set:

- `requires_approval: true`
- `safe_by_default: false`

## Verifier Bridge

The command bus now persists verifier-oriented result data into queue entries after dispatch.

Queue entry verification fields:

- `verification.mode`
- `verification.status`
- `verification.checks`
- `verification.summary_path`
- `verification.event_log_path`
- `verification.approval_request_path`

Additional execution result fields:

- `run_id`
- `guard`
- `trust`
- `error`

This gives the control plane a stable post-run record without needing a larger runner rewrite.

The orchestrator and state engine now summarize:

- verified runs
- verification failures
- approval-required runs
- blocked runs

Legacy queue hygiene is handled separately via:

- `pwsh -File .\run_command_bus_hygiene.ps1`

Verifier normalization for older transitional entries is available via:

- `pwsh -File .\run_command_bus_hygiene.ps1 -NormalizeVerification`

## Supported Verification Modes

- `command_success`
- `runner_self_test`
- `log_append`
- `state_engine_report`

## Operator Guidance

Prefer v2 fields for all new tasks.

For old tasks:

- they still run
- missing fields are defaulted by the loader
- they should be upgraded when touched
