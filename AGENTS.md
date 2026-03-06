# Repository Guidelines

## Purpose and Scope
This repository is an operations and automation workspace under `C:\Users\volke\Vo3lk3r`. Contributions should improve reliability, safety, and traceability of the runner ecosystem, not just add features. Treat this repo as production-adjacent: favor reversible changes, explicit logs, and low-risk defaults.

Primary contribution scope:
- `01_CORE/vo3lkr_runner_pack_BC_telemetry_trust_v1/` for runner logic and execution scripts.
- `tools/` for workspace-level health, bootstrap, and guard automation.
- `docs/` for operator-facing documentation tied to actual behavior.
- `config/` for policy and platform configuration.

Restricted scope:
- `03_ARCHIVE/` and `05_BACKUP/` are historical snapshots. Do not modify unless the PR explicitly targets archive hygiene or restoration workflows.
- `telemetry/` and `04_OUTPUT/` are generated artifacts. Do not hand-edit generated files.

## Project Structure and Module Ownership
- `01_CORE/.../vo3lkr_runner/`: Python runtime modules (`planner.py`, `guard.py`, `executor.py`, `telemetry.py`, `trust.py`).
- `01_CORE/.../scripts/`: PowerShell orchestration entry points (`bootstrap.ps1`, `run.ps1`, `run_latest_safe.ps1`, `self_test.ps1`, `approve.ps1`).
- `01_CORE/.../tasks/examples` and `tasks/inbox`: YAML task definitions and queued execution inputs.
- `tools/healthcheck`: workspace diagnostics and JSON/Markdown report generation.
- `tools/repo_guardian`: preflight and staged risk scanning for git changes.
- `.githooks/pre-commit`: secret gate (blocks `.env*`, key material, token-like patterns).

Ownership model for multi-agent or LLM-assisted changes:
- Planner role: defines minimal change set and success criteria.
- Guard role: validates policy impact, risky commands, and blast radius.
- Executor role: applies code or script changes only inside approved paths.
- Verifier role: runs smoke checks and confirms generated artifacts.
When one contributor handles multiple roles, they must still document each step in PR notes.

## Build, Run, and Development Commands
Run commands from repo root unless stated otherwise.

- `powershell -File .\run_healthcheck_hardened.ps1`
  Executes full workspace health checks and writes reports under `output\task_logs\healthcheck\`.
- `.\run_healthcheck_hardened.cmd`
  Recommended on Windows PowerShell hosts with restrictive execution policy; launches the hardened healthcheck via `-ExecutionPolicy Bypass`.
- `.\run_command_bus.cmd`
  Recommended on Windows PowerShell hosts with restrictive execution policy; launches command-bus operations via `-ExecutionPolicy Bypass`.
- `.\run_command_bus_hygiene.cmd`
  Recommended on Windows PowerShell hosts with restrictive execution policy; launches command-bus hygiene via `-ExecutionPolicy Bypass`.
- `pwsh -File .\tools\repo_guardian\repo_guardian.ps1 -Mode preflight`
  Scans repository state for secrets, risky staged changes, and guard issues.
- `pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\bootstrap.ps1`
  Creates `.venv` and prepares local Python runtime without external package dependencies.
- `pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\self_test.ps1`
  Smoke-tests the runner using a safe example task in Mode B.
- `pwsh -File .\01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\scripts\run_latest_safe.ps1 -Dashboard`
  Executes the newest inbox task with preflight and refreshes dashboard artifacts.

## Coding Style and Naming Conventions
PowerShell:
- Use 2-space indentation and place `param(...)` blocks at top of script.
- Prefer explicit failures with `$ErrorActionPreference = "Stop"`.
- Keep script names action-oriented (`run_latest_safe.ps1`, `generate_dashboard.ps1`) and avoid vague names like `misc.ps1`.

Python:
- Use `snake_case.py` module names, `PascalCase` classes, and `UPPER_SNAKE_CASE` constants.
- Keep orchestration logic small and composable; avoid embedding policy constants directly in execution code.

Task YAML:
- New inbox tasks should follow `yyyyMMdd_HHmmss_<slug>.yaml`.
- Keep steps explicit and safe by default (`mkdir`, `write_file`) before introducing higher-risk actions.

General:
- Default to ASCII text unless existing file encoding requires Unicode.
- Add brief comments only when control flow or safety rationale is non-obvious.

## Testing and Validation Requirements
There is no formal unit-test suite configured at root level, so script-driven validation is mandatory.

Minimum validation before opening a PR:
1. `run_healthcheck_hardened.ps1`
2. `repo_guardian.ps1 -Mode preflight`
3. Runner `self_test.ps1`

Operator note:
- On hosts where `powershell -File` is blocked by execution policy, use `run_healthcheck_hardened.cmd` or invoke PowerShell with `-ExecutionPolicy Bypass`.
- Apply the same pattern to command-bus entrypoints (`run_command_bus.cmd`, `run_command_bus_hygiene.cmd`).

If your change touches execution flow, also run:
- `run_latest_safe.ps1 -NoPreflight` (optional fast pass after a full verified run)
- A representative inbox task via `scripts\run.ps1` or `run_latest_safe.ps1`

Expected evidence in PR:
- Command list actually executed.
- Pass/warn/block status and relevant exit codes.
- Artifact paths (example: `output\task_logs\healthcheck\healthcheck_YYYYMMDD_HHMMSS`).

## Commit, Branch, and Pull Request Guidelines
Branch naming:
- `feature/<topic>`, `fix/<topic>`, `chore/<topic>`, `docs/<topic>`.

Commit messages:
- Use scoped, imperative style: `<scope>: <summary>`.
- Examples:
  - `runner: fix telemetry root fallback order`
  - `healthcheck: add disk threshold warning detail`
  - `docs: clarify safe execution workflow`

Pull requests must include:
- Problem statement and intended outcome.
- Files/paths changed and why.
- Validation commands and outcome summary.
- Risks and rollback plan for config/policy changes.
- Screenshots or report references when dashboards/output shape changed.

Keep each PR focused. Do not mix runner refactors, backup updates, and unrelated doc rewrites in one branch.

## Security, Policy, and Operational Guardrails
- Never commit secrets, key material, or sensitive env files (`01_SYSTEM/SECRETS/`, `.env*`, `*.pem`, `id_rsa`).
- Do not paste secret values into issues, PRs, logs, or screenshots.
- Treat network access and destructive actions as opt-in and explicitly justified.
- Keep all operations inside the sandbox workspace root.
- Preserve auditability: logs and telemetry are append-first artifacts and should not be rewritten.

Definition of done:
- Change is minimal and reversible.
- Required validations were run and documented.
- No secret leakage risk introduced.
- Documentation was updated if behavior, policy, or operator flow changed.
