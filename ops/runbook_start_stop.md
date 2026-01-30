# Runbook: Start & Stop

## 1. System Start (Cold Boot)
1. **Environment Check**: Ensure `.env` exists and is populated.
2. **Setup Check**: Run `python src/setup_check.py`.
3. **Core Services**:
   - Start MCP Server: `python src/mcp_server.py`.
   - Start Orchestrator: `python src/agent_orchestrator.py`.
4. **Verification**: Check `registers/audit_log.csv` for successful initialization.

## 2. System Stop (Graceful Shutdown)
1. **Signal Interlock**: Trigger Omega Interlock if manual halt is required.
2. **Flush State**: Ensure all `SharedStateManager` locks are released and state is persisted to disk.
3. **Terminate Processes**: Stop all running Python workers.
4. **Final Sync**: Run `scripts/repo_hygiene.ps1` to cleanup temp files.

## 3. Troubleshooting
- **Zombie Processes**: Use `Get-Process python | Stop-Process` in PowerShell if services hang.
- **Lock Contention**: Delete `*.lock` files in `docs/ssot/` if the system blocks on startup.
