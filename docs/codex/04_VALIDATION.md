# 04 Validation

## Baseline Commands
- FAST (documented): `\.venv\Scripts\python.exe -m pytest -q`
- FAST fallback: `\.venv\Scripts\python.exe -m pytest tests/smoke -q`
- FULL (permission-gated): `pwsh ./vo3lkr.ps1 verify`

## Last Run
- Command: `\.venv\Scripts\python.exe -m pytest -q`
- Result: FAIL (exit 1)
- Duration: ~257 seconds

## Expected Results
- FAST should return exit code 0 for healthy baseline.
- On failure, first failing test should be isolated and fixed one issue per loop.

## Known Issues
- Multiple failures in baseline suite.
- Async/logging teardown path emits `I/O operation on closed file` errors.
