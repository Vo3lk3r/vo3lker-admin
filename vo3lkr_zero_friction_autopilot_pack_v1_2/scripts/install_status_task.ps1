param(
    [string]$TaskName = "VO3LK3R ZeroFriction Status v1.2",
    [int]$EveryMinutes = 30
)

$ErrorActionPreference = "Stop"

$scriptPath = Resolve-Path (Join-Path $PSScriptRoot "run_one_line_status.ps1")
$action = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

Write-Host "Installiere Task: $TaskName"
Write-Host "Intervall: alle $EveryMinutes Minuten"
Write-Host "Aktion: $action"

schtasks /Create /TN "$TaskName" /TR "$action" /SC MINUTE /MO $EveryMinutes /F | Out-Host

Write-Host "Task installiert."
Write-Host "Nächste Schritte:"
Write-Host "1) Testlauf: schtasks /Run /TN `"$TaskName`""
Write-Host "2) Status prüfen: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
