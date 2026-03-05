# Autopilot Control Loop Hardening

## Goal

Add a deterministic single-cycle autopilot path that processes one queued task through:

1. plan
2. guard
3. execute
4. verify
5. log

## New Files

- `01_CORE/autopilot/task_schema.json`
- `01_CORE/autopilot/guard_router.py`
- `01_CORE/autopilot/execution_coordinator.py`
- `01_CORE/autopilot/verification_engine.py`
- `01_CORE/autopilot/run_ledger.py`
- `01_CORE/autopilot/run_once.py`
- `05_SCRIPTS/vo3lkr_autopilot_once.ps1`

## Supported Task Types

- `healthcheck`
- `repo_guardian_preflight`
- `dashboard_start`
- `self_test`
- `queue_worker_once`
- `system_scan`
- `status_snapshot`
- `workflow_evidence`
- `ticket_evidence`
- `incident_evidence`

Other task types are normalized but blocked until explicitly supported.

## Coverage Model

Executable task types:

- `healthcheck`
- `repo_guardian_preflight`
- `dashboard_start`
- `self_test`
- `queue_worker_once`
- `system_scan`

Supervision-only task types:

- `status_snapshot`
- `workflow_evidence`
- `ticket_evidence`
- `incident_evidence`

Supervision-only tasks do not replay the original command. They validate local evidence such as:

- state files
- workflow definitions
- ticket records
- incident ticket references

## Queue Lifecycle

Raw queue entry:
- read from `01_CORE/queue/queue.json`

Normalized task:
- translated into the schema in `task_schema.json`

Guard decision:
- allow
- deny
- require approval

Execution:
- runs only allowlisted local scripts

Verification:
- checks real artifact/state, not only exit code

Ledger:
- writes JSON and JSONL records under `telemetry/logs/YYYYMMDD/`

## Operator Command

```powershell
pwsh -File .\05_SCRIPTS\vo3lkr_autopilot_once.ps1
```

Integrated queue worker:

```powershell
pwsh -File .\01_CORE\queue\queue_worker.ps1 -MaxTasks 1
```

`01_CORE\queue\queue_worker.ps1` now delegates to the hardened single-cycle autopilot path and updates the live queue incrementally.

## Validation Pattern

Use temporary copies when validating:

1. copy queue/trust/runners files into a temp folder
2. write one safe queued task into the temp queue
3. run `vo3lkr_autopilot_once.ps1` with override paths
4. inspect:
   - updated temp queue
   - updated temp trust
   - telemetry run ledger

## Safety Notes

- no network access
- no out-of-root paths
- destructive tasks require explicit approval token
- unsupported task types are blocked by default
