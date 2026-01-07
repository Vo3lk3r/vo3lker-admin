# Vo3lk3r MCP Scaffold

This scaffold adds a local MCP server that exposes a small, safe tool surface for your
`vo3lkr-setup-check` orchestrator.

## References
- MCP spec: https://modelcontextprotocol.io/specification/
- Python SDK: https://github.com/modelcontextprotocol/python-sdk

## Install (Windows / PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -U pip
pip install "mcp[cli]"
```

## Run (stdio)
```powershell
$env:VO3LK3R_SETUP_CHECK_ROOT="C:\\Users\\volke\\Vo3lk3r\\02_PROJECTS\\vo3lkr-setup-check"
python .\server.py
```

## Tools exposed
- vo3lkr_ping
- vo3lkr_doctor_run
- vo3lkr_doctor_install
- vo3lkr_meta_governor

## Security notes
- No arbitrary command execution: only whitelisted `vo3lkr.ps1` subcommands.
- Uses argument arrays (no shell=True) to avoid quoting/injection issues.
- Keep local unless you add authentication and strict network binding.
