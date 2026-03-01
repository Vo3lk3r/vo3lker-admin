# CODEX PROMPT (English) — Build AI Automations Manager (MVP)

You are working inside a local repository. Create a minimal, safe "AI Automations Manager" module.
Hard constraints:
- NEVER print or store secrets.
- Only operate inside allowlisted base paths from config.
- Default mode must be non-destructive (read-only checks + logs).
- Provide German user-facing docs/messages.

Deliverables:
1) Python package: src/automation_manager with:
   - main.py (CLI: --once --config PATH)
   - config loader (YAML)
   - state store (JSON)
   - logger (file)
2) Plugins:
   - git_guard.status(repo_path): runs "git status" and returns summary.
   - file_watch.scan_folder(folder, pattern): list matching files (no delete/move).
3) Example config: config/automations.yaml
4) Runbooks (German): Windows Task Scheduler setup + Safety Gates.
5) Tests (optional): basic unit tests for allowlist + config parsing.

Execution:
- Manager should exit with code 0 if no due tasks or AUTOPILOT_OFF=1.
- If a task fails, record error_count; pause after 3 consecutive failures.
