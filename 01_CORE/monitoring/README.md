# monitoring

Local VO3LK3R module.

- Scope: C:\Users\volke\Vo3lk3r
- Network: off by default
- Logging: required
- Dashboard runtime: `start_dashboard.ps1` nutzt fuer FastAPI/uvicorn nur noch die isolierte Runtime unter `01_CORE\monitoring\.runtime\control_center\` mit dediziertem Package-Root und faellt sonst sicher auf `telemetry_server.py` zurueck.
- Dependency bootstrap: `pwsh -File .\01_CORE\monitoring\scripts\bootstrap_control_center_runtime.ps1`
- Pinned API stack: `fastapi==0.135.1`, `uvicorn==0.41.0`, `pydantic==2.12.5`, `pydantic-core==2.41.5`, `psutil==7.2.2`
