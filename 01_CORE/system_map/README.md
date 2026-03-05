# VO3LK3R System Map Engine

The System Map Engine scans the VO3LK3R workspace and generates:

- `01_CORE/system_map/out/SYSTEM_MAP.json` (inventory registry)
- `01_CORE/system_map/out/SYSTEM_MAP.md` (readable report)
- `01_CORE/system_map/out/SYSTEM_MAP.mmd` (Mermaid dependency graph)

## Safety

- Works only inside `C:\Users\volke\Vo3lk3r`
- Never reads outside sandbox root
- No command execution in the scan engine
- Secret-like files are marked as `blocked` by filename and content is not read

## Run

```powershell
pwsh -File .\05_SCRIPTS\vo3lkr_map.ps1
```
