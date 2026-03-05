# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Sandbox Rules (Non-Negotiable)

- Operate exclusively within `C:\Users\volke\Vo3lk3r` (the Root).
- Never read, copy, zip, or commit anything under `01_SYSTEM\SECRETS\`.
- Network access is OFF by default. Requires explicit token: `NETWORK_OK:<task_id>`.
- Destructive commands (rm/del/rd /s, etc.) are blocked unless explicitly allowed with a token.
- SSOT for mission context: `01_SYSTEM/CONTEXT.md` | Policy: `01_SYSTEM/POLICY.md`

## Commands

Run all commands from the repo root unless stated otherwise.

**Setup (first time or after changes):**
```powershell
pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\bootstrap.ps1
```
Creates `.venv` and prepares the local Python runtime (no external packages required).

**Run a task (safe mode with preflight):**
```powershell
pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\run_latest_safe.ps1 -Dashboard
```

**Smoke-test the runner:**
```powershell
pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1
```

**Workspace health check:**
```powershell
powershell -File .\run_healthcheck_hardened.ps1
```
Reports land under `output\task_logs\healthcheck\`.

**Security preflight (run before every commit):**
```powershell
pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight
pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode staged
```
Exit codes: `0` = OK, `1` = warnings only, `2` = blocked.

**Governor / Autopilot (single cycle):**
```powershell
python .\01_CORE\governor\meta_governor_v3.py --once
```

**Control Center API validation:**
```powershell
pwsh -File .\01_CORE\monitoring\scripts\bootstrap_control_center_runtime.ps1
pwsh -File .\01_CORE\monitoring\scripts\start_dashboard.ps1
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()
(Invoke-WebRequest "http://127.0.0.1:$port/api/system/map").StatusCode      # expect 200
(Invoke-WebRequest "http://127.0.0.1:$port/api/cluster/status").StatusCode  # expect 200
```

## Architecture

### Execution Pipeline

Every task flows through: **Plan -> Guard -> Execute -> Telemetry -> Trust update**

The Python runner package lives at:
`01_CORE/vo3lkr_runner_pack_BC_telemetry_trust_v1/vo3lkr_runner/`

| Module | Role |
|---|---|
| `planner.py` | Parses task YAML into a typed `Plan` with ordered steps |
| `guard.py` | Validates policy impact, risky commands, and network usage |
| `approvals.py` | Generates/verifies approval tokens for blocked steps |
| `executor.py` | Applies each step (mkdir, write_file, shell, etc.) |
| `telemetry.py` | Appends run events and writes summaries |
| `trust.py` | Updates `trust.json` after each run (success/blocked/failure) |
| `runner.py` | Orchestrates all modules end-to-end |

PowerShell entry points in `scripts/`:
- `bootstrap.ps1` — venv setup
- `run.ps1` / `run_latest_safe.ps1` — task execution with optional preflight
- `self_test.ps1` — smoke test with a safe example task
- `generate_dashboard.ps1` / `approve.ps1` — dashboard refresh and approval flow

### Trust System

`01_CORE/trust/trust.json` gates autonomous operation:
- `trust_score < 0.5` → manual approval required
- `trust_score > 0.7` → Autopilot allowed

### Governor / Autopilot Loop (`meta_governor_v3.py`)

Runs every 5 seconds (or `--once`):
1. System-Map scan
2. Task generation (10-minute interval, writes to `01_CORE/queue/queue.json`)
3. Queue prioritization and runner execution
4. Verification
5. Self-repair on failure (via `01_CORE/repair/self_repair_engine.py`)
6. Trust update

Higher-level governors: `architect_xo3.py` (60-second cycle, patchset generation), `god_prompt_xo4.py` (agent collaboration), `singularity_xo5.py` (adds patch verification + self-repair).

### Control Center API

Implemented in `01_CORE/monitoring/app/vo3lkr_control_center.py`:
- `GET /api/system/map` — current module/agent inventory
- `GET /api/system/audit` | `/improvements` | `/trust`
- `GET /api/cluster/status`

### Key Paths

| Path | Purpose |
|---|---|
| `01_SYSTEM/` | Policy, Context, Secrets (Secrets are off-limits) |
| `01_CORE/` | Runner, Governor, Monitoring, Repair modules |
| `tools/repo_guardian/` | Pre-commit risk scanner |
| `tools/healthcheck/` | Workspace diagnostics |
| `04_OUTPUT/` | Generated artifacts (do not hand-edit) |
| `05_BACKUP/` | Rotating snapshots (write-only target) |
| `06_REGISTRY/` | Inventory/index manifests (SSOT register) |
| `03_ARCHIVE/` | Historical snapshots — do not modify unless explicitly targeting archive hygiene |
| `telemetry/` | Generated telemetry — do not hand-edit |

Task YAML inbox: `01_CORE/vo3lkr_runner_pack_BC_telemetry_trust_v1/tasks/inbox/`
Task filename convention: `yyyyMMdd_HHmmss_<slug>.yaml`

## Validation Before Committing

1. `run_healthcheck_hardened.ps1`
2. `repo_guardian.ps1 -Mode preflight`
3. `self_test.ps1`

If execution flow changed, also run `run_latest_safe.ps1` with a representative inbox task.

## Coding Conventions

**PowerShell:** 2-space indent, `param(...)` at top, `$ErrorActionPreference = "Stop"`, action-oriented script names.

**Python:** `snake_case.py` modules, `PascalCase` classes, `UPPER_SNAKE_CASE` constants. Keep orchestration logic small and composable; policy constants belong in config, not execution code.

**Commits:** `<scope>: <summary>` (e.g., `runner: fix telemetry root fallback order`).

**Branches:** `feature/<topic>`, `fix/<topic>`, `chore/<topic>`, `docs/<topic>`.
