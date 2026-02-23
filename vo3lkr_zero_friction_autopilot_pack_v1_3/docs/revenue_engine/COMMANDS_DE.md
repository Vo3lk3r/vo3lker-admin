# Revenue SAFE MODE – Befehle (DE)

## 1) Komplettlauf (empfohlen)
```powershell
pwsh -File .\tools\revenue_all_in_one.ps1 -NoMirror
```

## 2) Kernlauf (Fallback)
```powershell
pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror
```

## 3) Tages-Bundle
```powershell
pwsh -File .\tools\revenue_daily_bundle.ps1 -NoMirror
```

## 4) Status & Diagnosen
```powershell
pwsh -File .\tools\revenue_system_status.ps1
pwsh -File .\tools\revenue_doctor.ps1
pwsh -File .\tools\revenue_gate_check.ps1
pwsh -File .\tools\revenue_review_apply.ps1
```

## 5) Planung & Zusammenfassungen
```powershell
pwsh -File .\tools\revenue_weekly_review.ps1
pwsh -File .\tools\revenue_monthly_rollup.ps1
pwsh -File .\tools\revenue_morning_brief.ps1 -NoMirror
pwsh -File .\tools\revenue_evening_wrap.ps1 -NoMirror
```

## 6) Defaults & Safety
```powershell
pwsh -File .\tools\revenue_restore_defaults.ps1
pwsh -File .\tools\revenue_restore_defaults.ps1 -DryRun
New-Item -ItemType File -Path .\REVENUE_OFF -Force
Remove-Item .\REVENUE_OFF -Force
```

## 7) Optional Task (wenn schtasks verfügbar ist)
```powershell
pwsh -File .\tools\install_revenue_allinone_schtask.ps1
pwsh -File .\tools\uninstall_revenue_allinone_schtask.ps1
```
