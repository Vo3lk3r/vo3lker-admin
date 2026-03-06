# VO3LK3R Workspace Map

## Purpose

This document is a concise operator-facing map of the VO3LK3R workspace under `C:\Users\volke\Vo3lk3r`.

Related docs index:

- `docs/INDEX.md`

Machine-readable variant:

- `docs/workspace_map.json`

## Documentation Map

- `docs/INDEX.md`
  Main navigation page for architecture, operations, and engine docs.
- `docs/SYSTEM_ARCHITECTURE.md`
  High-level system structure and canonical entry points.
- `docs/STATE_ENGINE.md`
  Current state model and snapshot behavior.
- `docs/OBSERVABILITY_ENGINE.md`
  Observability summaries and control-plane visibility.
- `docs/operations/control_plane_runbook.md`
  Safe operator workflow for command bus actions.

## Folder Map

- `01_CORE`
  Core system modules, orchestration, runners, agents, observability, and business engines.
- `01_SYSTEM`
  System-level configuration and local platform assets.
- `02_PROJECTS`
  Project-specific workspaces and initiatives.
- `03_ARCHIVE`
  Historical snapshots. Do not modify during normal development.
- `03_DOCS`
  Older documentation set.
- `04_OUTPUT`
  Primary generated reports, inventories, and task logs.
- `05_BACKUP`
  Backup artifacts and restoration material.
- `05_SCRIPTS`
  Operational PowerShell command surface.
- `06_REGISTRY`
  Additional registry-related assets.
- `agents`
  Root-level placeholder area for agents.
- `config`
  Shared configuration files.
- `docs`
  Current operator-facing documentation.
- `output`
  Fallback generated output location.
- `telemetry`
  Telemetry artifacts.
- `tools`
  Health, guard, and workspace utility tooling.

## Control Plane

- `01_CORE\orchestrator`
  Main coordinated system run layer.
- `01_CORE\state_engine`
  Current system snapshot, state history, and module summary.
- `01_CORE\agent_registry`
  Canonical agent inventory and registry summaries.
- `01_CORE\command_bus`
  Safe task request queue and dispatch lifecycle.
- `01_CORE\observability`
  Consolidated observability summaries and reports.
- `01_CORE\monitoring`
  Dashboard and monitoring support.
- `01_CORE\control_center`
  Control Center dashboard/API surface.
- `01_CORE\control_matrix`
  Control Matrix operator UI.

### Control-Plane Data Flow

Typical bounded system flow:

1. `run_system.ps1` starts the orchestrator in `01_CORE\orchestrator`.
2. The orchestrator runs or skips bounded modules such as healthcheck, repo guard, agent registry, command bus, inventory, state engine, and observability.
3. `01_CORE\agent_registry` writes canonical agent metadata used by operators and control-plane views.
4. `01_CORE\command_bus` accepts, snapshots, and dispatches safe task requests.
5. `01_CORE\state_engine` reads orchestrator results and command-bus artifacts, then writes `current_state.json`.
6. `01_CORE\observability` reads state, command-bus, and reporting artifacts, then writes consolidated observability summaries.
7. `01_CORE\control_center` and `01_CORE\control_matrix` present operator-facing dashboard views from those artifacts.

## Root Entry Scripts

- `run_control_menu.ps1`
  Root-level control menu for the main PowerShell entry scripts.
- `run_dev_agent_bootstrap.ps1`
  Runs the dev-agent foundation refresh for system map, agent registry, state, observability, and status.
- `run_dev_agent.ps1`
  Runs the default dev-agent sequence: bootstrap, verify, and final status refresh.
- `run_dev_agent.cmd`
  Starts the same default dev-agent sequence via `-ExecutionPolicy Bypass`.
- `run_dev_agent_commit_prep.ps1`
  Builds a safe commit-preparation report and separates source/docs from generated artifacts.
- `run_dev_agent_commit_plan.ps1`
  Generates a concrete branch and commit proposal from the commit-prep report.
- `run_dev_agent_stage_plan.ps1`
  Generates a safe `git add` proposal script from the commit plan.
- `run_dev_agent_stage_apply.ps1`
  Applies staging only for files allowed by the current commit plan.
- `run_dev_agent_release_prep.ps1`
  Generates a compact release-preparation report with branch, commit, and next steps.
- `run_dev_agent_push_plan.ps1`
  Generates a local push plan with branch, recent commits, and suggested push commands without using the network.
- `run_dev_agent_recover.ps1`
  Runs a safe recovery sequence for failed or warning foundation checks and refreshes verify/status artifacts.
- `run_load_secret_env.ps1`
  Loads `GITHUB_TOKEN`, `OPENAI_API_KEY`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID` from the protected `.env` into the current PowerShell process.
- `run_key_health.ps1`
  Runs the real external credential health check for GitHub, OpenAI, and Telegram and writes a JSON report under `tools\healthcheck\out`.
- `run_dev_agent_daily.ps1`
  Runs the daily dev-agent routine and stores a run manifest under `04_OUTPUT\output\dev_agent`.
- `run_dev_agent_status.ps1`
  Writes the current self-building dev-agent status SSOT.
- `run_dev_agent_verify.ps1`
  Verifies the dev-agent foundation and writes pass/warn/fail reports.
- `run_control_center_manifest.ps1`
  Validates the Control Center manifest and writes a small status artifact for the dev-agent layer.
- `run_vo3lkr_menu.ps1`
  Root-level launcher for the German terminal menu in `01_CORE\ops`.
- `run_system.ps1`
  Main orchestrator entry point.
- `run_agent_registry.ps1`
  Refreshes canonical agent registry artifacts.
- `run_state_engine.ps1`
  Refreshes current state and state history.
- `run_command_bus.ps1`
  Command bus queue, snapshot, enqueue, and dispatch entry point.
- `run_command_bus_hygiene.ps1`
  Queue hygiene, legacy backfill, and verifier normalization.
- `run_observability.ps1`
  Consolidated observability sync.
- `run_healthcheck_hardened.ps1`
  Hardened health and workspace diagnostics.
- `run_inventory.ps1`
  Inventory and section status generation.

Execution-policy fallback:

- `run_control_menu.cmd`
  Starts the main script control menu via `-ExecutionPolicy Bypass`.
- `run_key_health.cmd`
  Starts the key-health root wrapper via `-ExecutionPolicy Bypass`.
- `run_vo3lkr_menu.cmd`
  Starts the same terminal menu via `-ExecutionPolicy Bypass`.

## Secret And Key Operations

- Protected secret source:
  `01_SYSTEM\SECRETS\clean\.env`
- Root loader:
  `run_load_secret_env.ps1`
- Root health check:
  `run_key_health.ps1`
- Control-Center integration:
  `/api/control-center` now includes `key_health`
  and the monitoring UI shows a `Keys` status chip plus a `Run Key Health` action.

## Runner And Autopilot Surface

- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1`
  Guarded runner pack for safe task execution.
- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts`
  Includes `bootstrap.ps1`, `run.ps1`, `run_latest_safe.ps1`, `self_test.ps1`, `approve.ps1`, `command_bus.ps1`.
- `01_CORE\runners`
  Dedicated runner entrypoint folder for orchestrator-integrated PowerShell runners.
- `01_CORE\autopilot`
  Includes planning, task queueing, execution coordination, verification, retry, and policy routing modules.
- `01_CORE\queue`
  Queue-related runtime artifacts.

Concrete runner details:

- `automation_runner`
  - entrypoint: `01_CORE\runners\automation_runner.ps1`
  - role: `runner`
  - purpose: `system runner endpoint`
  - integration: `orchestrator_core`, `daily_run`
- `codex_runner`
  - entrypoint: `01_CORE\runners\codex_runner.ps1`
  - role: `runner`
  - purpose: `system runner endpoint`
  - integration: `orchestrator_core`, `daily_run`
- `patch_engine_runner`
  - entrypoint: `01_CORE\runners\patch_engine_runner.ps1`
  - role: `runner`
  - purpose: `system runner endpoint`
  - integration: `orchestrator_core`, `daily_run`
- `repo_guardian_runner`
  - entrypoint: `01_CORE\runners\repo_guardian_runner.ps1`
  - role: `runner`
  - purpose: `system runner endpoint`
  - integration: `orchestrator_core`, `daily_run`

## Agent Map

Primary concrete agent area:

- `01_CORE\agents`

Known concrete agent entries found:

- `planner_agent`
- `api_verifier_agent`
- `youtube_trend_agent`

Concrete agent details:

- `planner_agent`
  - source: `01_CORE\agents\planner_agent\agent.json`
  - entrypoint: `01_CORE\agents\planner_agent\agent.py`
  - role: `planner`
  - purpose: `Plan and prioritize safe operations`
  - capabilities: `healthcheck`, `backup`, `system_scan`, `trust_report`
- `api_verifier_agent`
  - source: `01_CORE\agents\api_verifier_agent\agent.json`
  - entrypoint: `01_CORE\agents\api_verifier_agent\agent.py`
  - role: `verifier`
  - purpose: `API flow build+deploy test`
  - capabilities: `healthcheck`, `backup`
- `youtube_trend_agent`
  - source: `01_CORE\agents\youtube_trend_agent.json`
  - entrypoint: `01_CORE\agents\youtube_trend_agent.py`
  - role: `analysis template agent`
  - purpose: `analyze youtube trends`
  - capabilities: `analysis`, `reporting`
  - governance: `prime_directive`, `reality_engine`, `meta_governor`

Broader agent ecosystem modules present in `01_CORE`:

- `agent_factory`
- `agent_kernel`
- `agent_runtime`
- `agent_brain`
- `agent_templates`
- `agent_tests`

Agent-kernel note:

- local smoke test: `python .\01_CORE\agent_kernel\kernel_core.py`
- local-only tools: `read_file`, `filesystem`, `browser`
- gateway-required tools: `search`, `playwright`, `qdrant`, `vector_query`

Registry summary snapshot:

- `total = 18`
- `runtime_agents = 3`
- `template_agents = 5`
- `pack_roles = 5`
- `runners = 4`
- `factory_agents = 1`

Source: `01_CORE\agent_registry\data\registry_summary.json`

## Business And Content Modules

- `01_CORE\content_factory`
- `01_CORE\economy_engine`
- `01_CORE\revenue_engine`
- `01_CORE\business_os`
- `01_CORE\pipelines`

## Mapping And Inventory Artifacts

- `01_CORE\system_map\system_map.json`
- `04_OUTPUT\output\inventory\latest.json`
- `01_CORE\agent_registry\data\registry_summary.json`
- `01_CORE\state_engine\data\current_state.json`

## Current Control-Plane Snapshot

From `01_CORE\state_engine\data\current_state.json`:

- `agent_registry.available = true`
- `command_bus.available = true`
- `command_bus.status = idle`
- `command_bus.queue_depth = 0`
