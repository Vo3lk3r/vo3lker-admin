# 05 Scorecard

## Snapshot (Loop 1)
- Baseline command: `\.venv\Scripts\python.exe -m pytest -q`
- Tests: FAIL (collected 863; multiple failures observed)
- Runtime: ~257s
- Diff size this run: docs-only bootstrap under `docs/codex/`
- Risk level: MEDIUM
- Current bottleneck: baseline suite instability (test failures + async/logging teardown errors)

## Trend
- Reproducibility improving via SSOT bootstrap, but code baseline still red.
