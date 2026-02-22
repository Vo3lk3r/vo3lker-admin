param(
    [string]$TaskName = "VO3LK3R ZeroFriction Release State v1.2",
    [string]$DailyAt = "21:30"
)

$ErrorActionPreference = "Stop"

$scriptPath = Resolve-Path (Join-Path $PSScriptRoot "run_release_state_snapshot.ps1")
$action = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

Write-Host "Installiere Task: $TaskName"
Write-Host "Zeit: taeglich $DailyAt"
Write-Host "Aktion: $action"

schtasks /Create /TN "$TaskName" /TR "$action" /SC DAILY /ST $DailyAt /F | Out-Host

Write-Host "Task installiert."
Write-Host "Nächste Schritte:"
Write-Host "1) Testlauf: schtasks /Run /TN `"$TaskName`""
Write-Host "2) Status prüfen: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
