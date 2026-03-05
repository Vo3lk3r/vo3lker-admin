# VO3LK3R MCP Stack

Production MCP stack bootstrap and operations for `C:\Users\volke\Vo3lk3r`.

## Layout

- `01_CORE/mcp/mcp_registry.json`: authoritative server registry (12 servers)
- `01_CORE/mcp/mcp_router.py`: tool-to-server routing with audit log
- `01_CORE/mcp/mcp_healthcheck.py`: runtime checks (running, port, tool response)
- `01_CORE/mcp/logs/mcp_router.log`: route audit log (JSON lines)
- `01_CORE/mcp/logs/mcp_status.json`: latest health snapshot

## Server Groups

- `core`: filesystem_mcp, github_mcp, sequential_thinking_mcp
- `web`: search_mcp, playwright_mcp, firecrawl_mcp
- `data`: qdrant_mcp, supabase_mcp
- `execution`: e2b_sandbox_mcp, docker_mcp
- `automation`: n8n_mcp
- `monitoring`: prometheus_mcp

## Safety

- Sandbox-root only paths
- No secret values are stored in registry, logs, or health files
- Network-dependent servers are marked with `network_required=true`
- Network should stay disabled unless explicitly enabled by operator policy

## Operations

```powershell
pwsh -File .\05_SCRIPTS\vo3lkr_mcp_start.ps1
pwsh -File .\05_SCRIPTS\vo3lkr_mcp_status.ps1
pwsh -File .\05_SCRIPTS\vo3lkr_mcp_stop.ps1
```

## Monitoring API

- `GET /api/mcp/servers` -> registry list
- `GET /api/mcp/status` -> latest/inline health snapshot
