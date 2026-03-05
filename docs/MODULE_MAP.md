# VO3LK3R Module Map

## Core Modules
- `01_CORE\orchestrator`: system orchestration and run aggregation
- `01_CORE\state_engine`: system state, transitions, snapshots
- `01_CORE\observability`: cross-module status aggregation and observability snapshots
- `01_CORE\agent_registry`: agent metadata and registry status
- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1`: guarded task execution
- `tools\healthcheck`: host and workspace health validation
- `tools\repo_guardian`: staged/preflight risk detection

## Current Orchestrator-Core Step Order
1. Healthcheck
2. Repo Guardian
3. OpenAI migration preflight
4. Agent registry
5. Inventory
6. State engine sync
7. Observability engine
8. Daily runner

## Current Status Semantics
- `pass`: step completed successfully
- `warn`: step completed with non-blocking issue
- `fail`: step failed or hard block detected
- `skipped`: disabled by parameter
- `dry_run`: planned but not executed

## Current Shared Report Paths
- `04_OUTPUT\output\system_reports\`
- `01_CORE\agent_registry\data\`
- `01_CORE\observability\data\`
- `04_OUTPUT\output\inventory\`
- `04_OUTPUT\output\task_logs\openai_migration\`
- `output\task_logs\healthcheck\`
- `tools\repo_guardian\out\`
