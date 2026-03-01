# ENV KERNEL

## Purpose
Provide one local runtime env source for supervisors and guard scripts.

## Files
- `config/.env.schema` (committed template)
- `config/.env.local.example` (committed example)
- `config/.env.local` (local placeholder, not for git)
- `scripts/load-env.ps1` (loader)

## Load behavior
- Loads `config/.env` if present.
- Loads `config/.env.local` if present.
- Never overrides existing process environment variables.
- Supports `KEY=VALUE`, ignores comments and empty lines.

## Start/Use
- `. .\scripts\load-env.ps1`
- Then run supervisor scripts.

## Troubleshooting
- Missing values: check file path and key format.
- Existing process env wins by design; clear process env to test file values.

## Logs
- Health status is written by `scripts/health_report.ps1` to `logs/supervisor/`.
