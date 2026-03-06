# CONTROL CENTER V5 OPERATIONS (DE)

## Taeglicher Ablauf

1. Preflight:
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\vo3lkr_policy_preflight.ps1
```

2. Daily Backup (mit Token):
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\vo3lkr_backup_daily.ps1 -Keep 14 -ApprovalToken APPROVE_DESTRUCTIVE_STEP
```

3. Dashboard-Daten aktualisieren:
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\control_center_v5\build_dashboard.ps1
```

## Restore-Test

DRYRUN:
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\restore_test.ps1 -Mode DRYRUN
```

APPLY (nur in `04_OUTPUT`):
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\restore_test.ps1 -Mode APPLY
```

## Troubleshooting

- Wenn Gate blockiert: Token/Allowlist pruefen (`vo3lkr_governance_gate.ps1`).
- Wenn Dashboard leer: `build_dashboard.ps1` erneut ausfuehren.
- Wenn Snapshot fehlt: zuerst `vo3lkr_snapshot_run.ps1 -Mode APPLY`.
- Logs immer in `04_OUTPUT\logs\` pruefen.

## Termius-Nutzung

Nur einfache Kommandos ohne Sonder-UI:
```powershell
cd C:\Users\volke\Vo3lk3r; pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\ops\vo3lkr.ps1
```
