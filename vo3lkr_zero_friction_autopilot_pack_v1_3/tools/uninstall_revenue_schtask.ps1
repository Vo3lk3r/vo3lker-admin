param(
    [string]$TaskName = "Vo3lk3r Revenue SAFE MODE"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

schtasks.exe /Delete /TN $TaskName /F | Out-Host
Write-Host "Task entfernt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Prüfen: schtasks /Query /TN `"$TaskName`""
