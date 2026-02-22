param(
    [string]$TaskName = "VO3LK3R ZeroFriction Status Board v1.2",
    [string]$DailyAt = "22:00"
)

$ErrorActionPreference = "Stop"

$scriptPath = Resolve-Path (Join-Path $PSScriptRoot "write_status_board.ps1")
$action = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

Write-Host "Installiere Task: $TaskName"
Write-Host "Zeit: taeglich $DailyAt"
Write-Host "Aktion: $action"

schtasks /Create /TN "$TaskName" /TR "$action" /SC DAILY /ST $DailyAt /F | Out-Host

Write-Host "Task installiert."
Write-Host "Nächste Schritte:"
Write-Host "1) Testlauf: schtasks /Run /TN `"$TaskName`""
Write-Host "2) Status prüfen: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
