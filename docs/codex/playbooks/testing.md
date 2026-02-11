# Playbook: Testing

## FAST
- Primary: `\.venv\Scripts\python.exe -m pytest -q`
- Fallback: `\.venv\Scripts\python.exe -m pytest tests/smoke -q`
- Timeout: 5 minutes

## FULL (permission-gated)
- `pwsh ./vo3lkr.ps1 verify`

## Triage
1. Capture first failing test.
2. Classify ENV/CODE/CONFIG.
3. Fix one issue only (WIP=1).
4. Re-run FAST.
