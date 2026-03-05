# VO3LK3R AI Control Center v5 (Deutsch)

## Start (Terminal-Menue)

```powershell
cd C:\Users\volke\Vo3lk3r
pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\vo3lkr.ps1
```

Alternativ mit Shim:

```powershell
C:\Users\volke\Vo3lk3r\01_CORE\ops\bin\vo3lkr.cmd
```

## Dashboard bauen und ansehen

```powershell
cd C:\Users\volke\Vo3lk3r
pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\control_center_v5\build_dashboard.ps1
start .\01_CORE\control_center_v5\dashboard.html
```

Erzeugte Dateien:
- `01_CORE\control_center_v5\data\dashboard.json`
- `01_CORE\control_center_v5\data\runs_last_50.json`
- `06_REGISTRY\CONTROL_CENTER_V5_INDEX.json`

## Sicherheitszusagen

- Root-only: nur `C:\Users\volke\Vo3lk3r`
- Secrets tabu: `01_SYSTEM\SECRETS\*`
- Netzwerk standardmaessig OFF
- Destruktive Schritte nur mit `APPROVE_DESTRUCTIVE_STEP` plus Allowlist
- Logs nach `04_OUTPUT\logs\`

## Governance

`vo3lkr_governance_gate.ps1` prueft vor Aktionen:
- Root-Guard
- Policy-JSON (wenn vorhanden)
- Netzwerk-Token (`NETWORK_OK:<task_id>`) bei Netzwerkaktionen
- Destruktiv-Token (`APPROVE_DESTRUCTIVE_STEP`) bei destruktiven Aktionen
- Allowlist-Pfade

## Termius One-Liner

```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\vo3lkr.ps1
```
