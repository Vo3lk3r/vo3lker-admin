# 01 Repo Map

## Top-Level Areas
- `src/`: core application, orchestrator, agents, governance, tracing, MCP server.
- `tests/`: large pytest suite (core/compliance/integration/smoke/eval/stress).
- `docs/`: architecture, testing, runbooks, plans, ops, SSOT-related docs.
- `config/`: runtime configuration and mesh/policy artifacts.
- `eval/`: evaluator framework.
- `tools/`: helper scripts (PowerShell + utilities).
- `vo3lkr.ps1`: main PowerShell orchestrator.

## Key Entry Points
- `src/setup_check.py`
- `src/mcp_server.py`
- `src/agent_orchestrator.py`
- `vo3lkr.ps1`

## Key Configs
- `pytest.ini`
- `pyproject.toml`
- `meta_governor_config.yaml`
- `.gitignore`

## Testing Surface
- FAST: `\.venv\Scripts\python.exe -m pytest -q`
- Alternative FAST (fallback): `\.venv\Scripts\python.exe -m pytest tests/smoke -q`
- FULL (heavier): `pwsh ./vo3lkr.ps1 verify`
