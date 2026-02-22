param(
    [string]$TaskName = "VO3LK3R ZeroFriction Health Summary v1.2",
    [string]$At = "08:20"
)

$ErrorActionPreference = "Stop"

$scriptPath = Resolve-Path (Join-Path $PSScriptRoot "run_health_summary.ps1")
$action = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

Write-Host "Installiere Task: $TaskName"
Write-Host "Zeit: taeglich $At"
Write-Host "Aktion: $action"

schtasks /Create /TN "$TaskName" /TR "$action" /SC DAILY /ST $At /F | Out-Host

Write-Host "Task installiert."
Write-Host "Nächste Schritte:"
Write-Host "1) Testlauf: schtasks /Run /TN `"$TaskName`""
Write-Host "2) Status prüfen: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
