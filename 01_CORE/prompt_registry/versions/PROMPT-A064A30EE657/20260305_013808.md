# Workspace Health Check

## Run
- `powershell -File .\run_healthcheck_hardened.ps1`

## Output
- `output\\task_logs\\healthcheck*`
- UTC timestamps in generated report files

## Safety
- No deletion without explicit `APPROVE_DELETE:<reason>`
- No network usage unless explicitly approved
- Secrets are never printed; only names/counts
